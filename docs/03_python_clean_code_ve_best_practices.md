# Python Clean Code, Hata Yönetimi ve Mimari Standartlar

Bu doküman, `news-scraper` projesinde uygulanan **Python temiz kod (Clean Code) prensiplerini**, **hata yönetim standartlarını**, **güvenlik yapılandırmalarını** ve **kod mimarisini** açıklamaktadır.

---

## 1. Kaynak Yönetimi: Context Manager (`with` Yapısı)

Projede veritabanı bağlantıları ve imleç (cursor) işlemlerinde kaynak sızıntılarını (Resource Leak) önlemek için Python'ın `Context Manager` (`with` bildirimi) yapısı kullanılmıştır.

### Avantajları:
* `cursor.close()` veya `conn.close()` gibi kapatma işlemlerinin manuel unutulmasını engeller.
* Herhangi bir exception oluştuğunda kaynakları otomatik olarak güvenle serbest bırakır.

```python
# Örnek Kullanım (db/repository.py)
with get_db_connection() as conn:
    with conn.cursor() as cursor:
        cursor.execute(query)
        rows = cursor.fetchall()
```

---

## 2. Güvenli Hata Yönetimi (Exception Handling)

Sistemde "Exception Swallowing" (hata yutma) veya genel `except Exception: pass` gibi hatalı kalıplar engellenmiştir.

### Uygulanan Standartlar:
1. **Spesifik İstisna Yakalama:** Ağ isteklerinde `requests.RequestException`, veritabanı işlemlerinde `psycopg2.Error` gibi spesifik hatalar öncelikli olarak yakalanır.
2. **Loglama ve Bilgilendirme:** Hata oluştuğunda kullanıcının ve sistemin bilgilendirilmesi için detaylı açıklama konsola/loga basılır (`[HATA]`, `[İSTİSNA YAKALANDI]`).
3. **Sistemin Kesintisiz Çalışması:** Tek bir haber URL'sinde hata oluştuğunda tüm tarama durmaz; ilgili URL log tablosuna aktarılarak döngü devam ettirilir.

---

## 3. Güvenlik ve Hassas Veri Yönetimi (`.env`)

Veritabanı bağlantı adresi ve kullanıcı bilgileri koda sabit (hardcoded) yazılmamıştır:

* **`.env` Dosyası:** `DATABASE_URL` gibi hassas çevre değişkenleri `.env` dosyasında tutulur ve `python-dotenv` kütüphanesi ile yüklenir.
* **`.gitignore` Koruması:** `.env` dosyası Git versiyon kontrolüne dahil edilmez, hassas verilerin sunuculara veya açık kaynak repolara sızması önlenir.
* **`.env.example` Şablonu:** Projeyi kuracak diğer geliştiriciler için örnek çevre değişkeni şablonu repoda sağlanır.

---

## 4. PEP 8 Standartları ve İsimlendirme Kuralları

Projedeki tüm modüller Python resmi stil rehberi PEP 8'e uygun olarak geliştirilmiştir:

| Yapı | Stil | Örnek |
| :--- | :--- | :--- |
| **Sınıf İsimleri** | `PascalCase` | `WebCrawler`, `ListNewsInteractive` |
| **Fonksiyon ve Metodlar** | `snake_case` | `get_active_sites_from_db`, `start_crawling` |
| **Değişkenler** | `snake_case` | `sites_to_crawl`, `valid_links` |
| **Sabitler (Constants)** | `UPPER_SNAKE_CASE` | `DEFAULT_REQUEST_TIMEOUT`, `HEADERS` |
| **Girintileme (Indentation)** | 4 Boşluk | Standard PEP 8 girintileme |

---

## 5. Uygulama Yaşam Döngüsü ve CLI Yönetimi (`main.py`)

Projenin tek bir giriş noktası (`main.py`) vardır. Komut satırı parametreleri (`sys.argv`) ile kullanıcı mod seçimi yapar:

* `python main.py webcrawler`: Tarama motorunu başlatır.
* `python main.py listnews`: Etkileşimli haber listeleme ekranını çalıştırır.

### Güvenli Kapanış Garantisi:
Komut satırı çalışması `try...finally` bloğu ile sarılmıştır. Uygulama ister başarıyla tamamlansın ister beklenmeyen bir hata fırlatsın, `finally` bloğunda `close_connection_pool()` otomatik olarak çağrılarak veritabanı bağlantı havuzu temiz kapatılır.
