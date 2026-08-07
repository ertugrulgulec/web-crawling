# Core Modülleri ve Kazıma Algoritması

Bu doküman, projenin çekirdek iş mantığını barındıran `core/web_crawler.py` ve `core/list_news_interactive.py` modüllerinin çalışma detaylarını ve veri çıkarma algoritmasını açıklamaktadır.

---

## 1. WebCrawler Sınıfı ve Oturum Yönetimi (core/web_crawler.py)

`WebCrawler` sınıfı, web sayfalarına HTTP istekleri atmaktan, HTML ağacını ayrıştırmaktan (parsing), linkleri filtrelemekten ve haber içeriklerini süzmekten sorumludur.

### HTTP Session ve Header Yapısı
Ağ isteklerinde `requests.Session()` kullanılır. Bu sayede TCP bağlantıları yeniden kullanılır (Keep-Alive) ve istek performansları artar. İsteklerde gerçek bir tarayıcı kimliği (`User-Agent`) sunulur.

```python
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://www.google.com/"
}
```

---

## 2. Sayfa Tarama ve Link Keşfi Algoritması

`openwl_site` metodu, hedef web sitesinin ana/kategori sayfasındaki tüm bağlantıları toplar ve filtreler.

```mermaid
flowchart TD
    A[Ana Sayfa HTML'i Çekilir] --> B[lxml.html.fromstring ile Parse Edilir]
    B --> C[Link XPath Sorgusu Çalıştırılır]
    C --> D[Her Link İçin Döngü]
    
    D --> E{İçerik Kontrolü}
    E -->|Sosyal Medya / Statik Dosya| F[Atla]
    E -->|Ana Sayfa ile Aynı Link| F
    E -->|Farklı Domain| F
    E -->|Geçerli Domain Haber Linki| G[valid_links Setine Ekle]
    
    G --> H[Haber Detay Sayfaları Taranır]
```

### Link Filtreleme Kuralları
- **Görsel/Statik Dosya ve Sosyal Medya Engeli:** `facebook`, `twitter`, `instagram`, `.jpg`, `.png`, `.css`, `.js` gibi ifadeler içeren URL'ler elenir.
- **Tekilleştirme:** URL'ler Python `set()` veri yapısında tutularak aynı linkin iki kez taranması engellenir.
- **Domain Doğrulaması:** `urlparse` ile çıkarılan `netloc` bilgisi hedef sitenin domain adı ile karşılaştırılır (`site_host in link_host`).

---

## 3. 2 Aşamalı Esnek Veri Çıkarma Stratejisi (Multi-Tier Fallback)

Haber detay verileri (başlık, özet, görsel, tarih, içerik) çekilirken dayanıklı (resilient) iki aşamalı bir yöntem uygulanır.

```mermaid
flowchart LR
    A[Detay Sayfası HTML Ağacı] --> B{1. Aşama: Veritabanı XPath}
    B -->|Eşleşti & Veri Döndü| C[Sonucu Kullan]
    B -->|Boş / Hatalı XPath| D{2. Aşama: Evrensel Meta & HTML Fallback}
    D -->|og:title / og:description / //article//p| C
    D -->|Eşleşme Bulunamadı| E[Boş Dize Döndür & Logla]
```

### Evrensel B Planı Kuralları (FALLBACK_XPATHS)

Veritabanında spesifik XPath kuralı tanımlanmamışsa veya sitedeki HTML yapısı değiştiyse aşağıdaki standart OpenGraph ve HTML5 kuralları sırasıyla denenir:

```python
FALLBACK_XPATHS = {
    "title": [
        "//meta[@property='og:title']/@content",
        "//meta[@name='twitter:title']/@content",
        "//h1/text()",
        "//title/text()"
    ],
    "spot": [
        "//meta[@property='og:description']/@content",
        "//meta[@name='description']/@content",
        "//meta[@name='twitter:description']/@content"
    ],
    "image_url": [
        "//meta[@property='og:image']/@content",
        "//meta[@name='twitter:image']/@content",
        "//article//img/@src",
        "//img/@src"
    ],
    "news_date": [
        "//meta[@property='article:published_time']/@content",
        "//meta[@name='pubdate']/@content",
        "//meta[@name='date']/@content",
        "//time/@datetime",
        "//time/text()"
    ],
    "content_body": [
        "//article//p",
        "//p"
    ]
}
```

---

## 4. Tarih Formatlama ve Normalizasyon (_normalize_date)

Farklı haber sitelerinden gelen tarih formatları veritabanı standartlarına (`YYYY-MM-DD HH:MM:SS.000`) dönüştürülür:

1. **ISO 8601 Formatı:** `2026-08-07T14:30:00+03:00` gibi dizgilerdeki timezone ekleri temizlenir.
2. **Türkçe / Avrupa Formatı:** `DD.MM.YYYY HH:MM:SS`, `DD.MM.YYYY` veya `DD/MM/YYYY` formatları tespit edilerek standart tarihe çevrilir.
3. **Varsayılan Değer:** Tarih ayrıştırılamazsa işlem anındaki zaman damgası (`datetime.now()`) atanır.

---

## 5. İnteraktif Haber Arama Modülü (core/list_news_interactive.py)

`ListNewsInteractive` sınıfı, veritabanına kaydedilmiş haberler arasında domain adı veya haber URL'ine göre arama yapar.

```python
from db.database import get_db_connection

class ListNewsInteractive:

    def list_news_interactive(self):
        print("\n--- HABER LİSTELEME ---")
        target_domain = input("Hangi domainden haber istiyorsun? (Örn: bbc, trthaber, hurriyet): ").strip().lower()

        if not target_domain:
            print("[UYARI] Domain boş bırakılamaz.")
            return

        try:
            with get_db_connection() as conn:
                with conn.cursor() as cursor:
                    query = """
                        SELECT n.title, n.spot, n.news_url, n.news_date, d.name, u.url AS target_url
                        FROM news n
                        LEFT JOIN domains d ON n.domain_id = d.id
                        LEFT JOIN urls u ON n.url_id = u.id
                        WHERE LOWER(d.name) LIKE %s OR LOWER(n.news_url) LIKE %s OR LOWER(u.url) LIKE %s
                        ORDER BY n.id DESC;
                    """
                    search_pattern = f"%{target_domain}%"
                    cursor.execute(query, (search_pattern, search_pattern, search_pattern))
                    rows = cursor.fetchall()
        except Exception as e:
            print(f"\n[HATA] Veritabanından veri çekilirken hata oluştu: {e}")
            return
```

- Veritabanı aramasında SQL `LIKE %s` joker karakteri ile büyük/küçük harf duyarsız arama yapılır ve sonuçlar en yeniden en eskiye doğru listelenir.
