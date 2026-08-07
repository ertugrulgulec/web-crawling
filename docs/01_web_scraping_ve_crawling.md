# Web Crawling ve Scraping Mimarisi

Bu doküman, `news-scraper` sistemindeki **Web Crawling ve Scraping** motorunun çalışma prensiplerini, HTML parsing tekniklerini, dinamik link keşfini ve gelişmiş veri çıkarma stratejilerini detaylandırmaktadır.

---

## 1. Temel İşleyiş: Web Crawling vs. Web Scraping

Sistem iki temel aşamadan oluşur:

| Aşama | İşlev | Kod Karşılığı |
| :--- | :--- | :--- |
| **Web Crawling (Bağlantı Tarama)** | Hedef sitenin ana/kategori sayfasındaki tüm HTML bağlantılarını (`<a href="...">`) otomatik olarak toplar ve filtreler. | `WebCrawler.openwl_site()` |
| **Web Scraping (Veri Çıkarma)** | Toplanan her haber URL'sine tek tek giderek sayfa içeriğinden başlık, özet, metin, tarih ve görseli çıkarır. | `WebCrawler._extract_from_detail()` |

---

## 2. HTML Parsing Motoru: `lxml` ve `XPath`

Sistemde HTML ayrıştırma (parsing) için Python'ın **`lxml`** kütüphanesi ve **`XPath`** sorgulama dili tercih edilmiştir.

### Teknik Avantajlar:
1. **Yüksek Performans:** `lxml`, C dilinde yazılmış `libxml2` kütüphanesini alt yapıda kullandığı için saf Python parser kütüphanelerine kıyasla çok daha hızlıdır.
2. **Esnek Sorgulama:** XPath, HTML ağacında hem aşağı (child) hem yukarı (parent/ancestor) hem de yatay (sibling) yönlü aramalara ve attribute/text bazlı filtrelemelere olanak tanır.
3. **Güvenli Sorgu Çalıştırma:** `_get_xpath_text()` metodu sayesinde hatalı veya boş dönen XPath ifadelerinde sistem çökmez, güvenli bir şekilde boş dize döndürür.

---

## 3. HTTP İstek ve Bağlantı Yönetimi

Web isteklerinin hızlı ve güvenilir bir şekilde gerçekleştirilmesi için aşağıdaki yapı kurulmuştur:

* **`requests.Session()` Entegrasyonu:** Her istekte yeni bir TCP bağlantısı açmak yerine oturum (`Session`) yeniden kullanılır. Bu sayede HTTP Keep-Alive bağlantıları ile performans artırılır.
* **HTTP Header (Tarayıcı Taklidi):** İsteklerin engel (block/rate-limit) yememesi için gerçek bir tarayıcıyı taklit eden `User-Agent`, `Accept`, `Accept-Language` ve `Referer` başlıkları otomatik olarak eklenir.
* **Zaman Aşımı (Timeout) Kontrolü:** İsteklerin kilitlenmesini önlemek için ana sayfa isteklerinde `DEFAULT_REQUEST_TIMEOUT`, haber detay isteklerinde `DEFAULT_DETAIL_TIMEOUT` uygulanır.

---

## 4. Link Keşfi ve Filtreleme Algoritması

Ana sayfadan toplanan ham bağlantılar (`raw_links`) şu aşamalardan geçerek doğrulanır:

1. **Bağlantı Tamamlama (`urljoin`):** Göreceli (relative) URL'ler (`/haber/123`) tam URL'ye (`https://site.com/haber/123`) dönüştürülür.
2. **Gereksiz Bağlantıları Eleme:** Sosyal medya bağlantıları (`facebook`, `twitter`, `instagram`), özel protokoller (`javascript:`, `mailto:`) ve statik dosyalar (`.jpg`, `.png`, `.css`, `.js`) elenir.
3. **Ana Sayfa Kendi Linkini Eleme:** Hedef sayfanın kendi URL'si listeden çıkarılır.
4. **Domain Sınırlaması (Host Matching):** `urlparse` ile bağlantının host adresi kontrol edilir. Sadece taranan domaine ait linkler kabul edilir (Dış sitelere kaçış engellenir).
5. **Tekilleştirme (`set`):** Mükerrer linklerin elenmesi için bağlantılar bir `set` yapısında toplanır.

---

## 5. Çok Aşamalı Veri Çıkarma Stratejisi (Multi-Tier Fallback Scraping)

Haber detaylarının çıkarılmasında **Aşamalı (Multi-Tier) Veri Çıkarma** mekanizması uygulanır:

```
[İçerik Sayfası]
       │
       ▼
 1. AŞAMA: Veritabanında Tanımlı Özel XPath Var mı? ──────► (Var & Başarılı) ──► Veriyi Kullan
       │
       ├─► (Boş veya Hatalı)
       ▼
 2. AŞAMA: Evrensel Meta ve HTML Fallback (B Planı) ─────► (Sırayla Dene) ────► Veriyi Kullan
       │
       ├─► (Yine Bulunamadı)
       ▼
 Boş Dize / Eksik Veri Loguna Gönder
```

### Aşama Kuralları:
* **1. Aşama (DB XPath):** `domain_xpaths` tablosundan gelen siteye özel XPath sorgusu çalıştırılır.
* **2. Aşama (Universal Fallback):** DB XPath'i tanımlanmamışsa, hatalıysa veya sayfada sonuç vermezse, sistem sırasıyla evrensel meta ve HTML etiketlerini dener:
  * **Title:** `og:title` ➔ `twitter:title` ➔ `//h1/text()` ➔ `//title/text()`
  * **Spot:** `og:description` ➔ `name='description'` ➔ `twitter:description`
  * **Image URL:** `og:image` ➔ `twitter:image` ➔ `//article//img/@src` ➔ `//img/@src`
  * **News Date:** `article:published_time` ➔ `name='pubdate'` ➔ `name='date'` ➔ `//time/@datetime` ➔ `//time/text()`
  * **Content Body:** DB XPath ➔ `//article//p` ➔ `//p` (20 karakterden uzun olan paragraflar birleştirilir).

---

## 6. Tarih Normalizasyon Motoru (`_normalize_date`)

Web sitelerinden çekilen farklı formatlardaki tarih verileri standart PostgreSQL timestamp formatına (`YYYY-MM-DD HH:MM:SS.000`) dönüştürülür:

* **ISO 8601 Formatları:** `2026-08-06T14:30:00+03:00` veya `2026-08-06T14:30:00Z` temizlenip standart tarihe çevrilir.
* **Türkçe / Avrupa Formatları:** `DD.MM.YYYY HH:MM:SS`, `DD.MM.YYYY`, `DD/MM/YYYY` kalıpları ayrıştırılır.
* **Tarih Yoksa / Parse Edilemezse:** Sistemin çalışmaya devam edebilmesi için anlık zaman damgası (`datetime.now()`) atanır.

---

## 7. Hata Yakalama ve Eksik Veri Yönetimi

* **Erişim Hataları:** HTTP status code 200 dışındaki yanıtlar veya bağlantı kopmaları yakalanarak işlem o link için güvenle sonlandırılır.
* **Eksik Veri Tespiti:** Haber detayından `title`, `spot` veya `content` alanlarından herhangi biri çekilemezse haber veritabanına eklenmez; ilgili URL ve hata nedeni `error_logs` tablosuna kaydedilir.
