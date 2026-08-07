# Proje Mimarisi, Test Sistemleri ve Sistem İşleyiş Rehberi

Bu doküman, `news-scraper` projesinin **genel mimarisini**, **son yapılan geliştirmeleri**, **uçtan uca sistem çalışma akışını** ve **test altyapısını** kapsamaktadır.

---

## 1. Proje Dizin Yapısı ve Modül Sorumlulukları

```
news-scraper/
├── main.py                     # CLI Giriş Noktası ve Yaşam Döngüsü Yönetimi
├── core/
│   ├── web_crawler.py          # Tarama, Link Keşfi ve Multi-Tier Scraping Motoru
│   ├── list_news_interactive.py# Etkileşimli CLI Haber Arama ve Listeleme Modülü
│   └── config.py               # Zaman Aşımı ve Sabit Parametreler
├── db/
│   ├── database.py             # Singleton ThreadedConnectionPool ve Context Manager
│   ├── repository.py           # SQL Sorguları (UPSERT, Site Listesi, Error Logs)
│   └── schema.sql              # Veritabanı Tablo Şemaları ve Kısıtlamaları
├── tests/
│   ├── test_fallback.py        # Multi-Tier Fallback ve Parser Birim Testleri
│   └── debug_xpath.py          # Canlı Sitede XPath Test ve Hata Ayıklama
└── docs/                       # Sistem Dokümantasyon Klasörü
```

---

## 2. Son Yapılan Mimari İyileştirmeler ve Geliştirmeler 🚀

Sisteme yapılan son güncellemeler ve mimari iyileştirmeler şunlardır:

1. **Repository Katmanı Temizliği (`db/repository.py`):**
   * Mükerrer tanımlanmış olan `get_active_sites_from_db()` fonksiyonu teke indirildi ve temizlendi.
   * `save_news_to_db()` fonksiyonunda `ON CONFLICT (news_url) DO UPDATE` yapısı güçlendirilerek mükerrer kayıtlar %100 engellendi.

2. **Threaded Connection Pool Entegrasyonu (`db/database.py`):**
   * `psycopg2.pool.ThreadedConnectionPool` ile veritabanı bağlantı havuzu kuruldu.
   * `@contextmanager` yapısı ile `with get_db_connection() as conn:` üzerinden güvenli bağlantı alımı ve otomatik havuza iade sağlandı.

3. **Multi-Tier Fallback Kazıma Motoru (`core/web_crawler.py`):**
   * Sayfa detaylarını çekmede aşamalı fallback sistemi kuruldu. İlk olarak veritabanı XPath'leri, sonuç alınamazsa evrensel meta etiketler (`og:title`, `og:description`, `og:image`, `article:published_time`) ve HTML fallback (`//article//p`, `//p`) kuralları devreye girer.

4. **Tarih Normalizasyon Motoru (`_normalize_date`):**
   * Farklı web sitelerinden gelen ISO 8601, Türkçe ve Avrupa tarih formatları ayıklanarak `YYYY-MM-DD HH:MM:SS.000` standartına dönüştürüldü.

5. **CLI Giriş Noktası ve Güvenli Kapanış (`main.py`):**
   * `python main.py webcrawler` ve `python main.py listnews` komutları eklendi.
   * `finally` bloğunda `close_connection_pool()` çağrılarak bağlantı sızıntıları önlendi.

6. **Birim ve Fallback Test Altyapısı (`tests/test_fallback.py`):**
   * Ağ bağlantısına ihtiyaç duymadan mock HTML string'leri üzerinden hem DB XPath'lerinin hem de Fallback mekanizmasının doğruluğunu test eden unittest yapısı kuruldu.

---

## 3. Uçtan Uca Sistem Çalışma Akışı (End-to-End Workflow)

```
                       ┌────────────────────────┐
                       │    python main.py      │
                       └───────────┬────────────┘
                                   │
                                   ▼
                       ┌────────────────────────┐
                       │  webcrawler / listnews │
                       └───────────┬────────────┘
                                   │
                  ┌────────────────┴────────────────┐
                  ▼                                 ▼
      [webcrawler seçildi]                  [listnews seçildi]
                  │                                 │
                  ▼                                 ▼
    get_active_sites_from_db()            ListNewsInteractive
                  │                        Veritabanından Haber
                  ▼                        Arama & Filtreleme
     Site & XPath Tanımları
                  │
                  ▼
         openwl_site(site)
      (Link Keşfi & Filtreleme)
                  │
                  ▼
     _extract_from_detail(url)
     Multi-Tier Fallback Scraping
                  │
                  ▼
     save_news_to_db(success) ────► PostgreSQL (UPSERT)
     save_errors_to_db(error) ────► PostgreSQL (Error Logs)
                  │
                  ▼
       close_connection_pool()
```

---

## 4. Test Altyapısı ve Çalıştırma

Sistemde iki farklı test ve hata ayıklama aracı bulunmaktadır:

### 1. Multi-Tier Fallback Birim Testi (`tests/test_fallback.py`)
Multi-Tier veri çıkarma stratejisini ve B planı meta etiket geçişlerini test eder.
```bash
python tests/test_fallback.py
```

### 2. Canlı XPath Hata Ayıklama (`tests/debug_xpath.py`)
Belirli bir haber URL'sinde yazılan XPath ifadelerini canlı olarak test etmeye olanak sağlar.
```bash
python tests/debug_xpath.py
```
