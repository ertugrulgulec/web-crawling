# News Web Crawler

Python ve PostgreSQL kullanılarak geliştirilmiş, veritabanı kontrollü (database-driven) ve 2 aşamalı esnek (multi-tier fallback) veri çıkarma mimarisine sahip bir web crawling & scraping projesidir.

---

## Proje Hakkında

Sistem, taranacak haber sitelerini ve kazıma kurallarını kod içerisine gömmek yerine doğrudan PostgreSQL veritabanından dinamik olarak okur. Keşfedilen haber detaylarını (başlık, özet, içerik, tarih, görsel) toplar, aynı haberin tekrar eklenmesini veritabanı seviyesinde (UPSERT) engeller ve hatalı durumları loglar.

---

## Mimari Özellikler

- **Dinamik Veritabanı Yönetimi:** Yeni web siteleri veya XPath kuralları koda dokunmadan veritabanına eklenir.
- **2 Aşamalı Esnek Veri Çıkarma (Tier-1 DB XPath -> Tier-2 Meta Fallback):** Veritabanı kuralları boş veya bozuk olduğunda evrensel OpenGraph (`og:title`, `og:description`, `og:image`) ve HTML5 etiketlerine otomatik düşüş sağlar.
- **Çift Kayıt Önleme (UPSERT):** `news_url` üzerindeki tekillik kuralı (`UNIQUE INDEX`) ile aynı haber tekrar taranırsa duplike satır açmaz, mevcut kaydı günceller.
- **Performanslı Bağlantı Havuzu (ThreadedConnectionPool):** PostgreSQL bağlantıları `db/database.py` modülündeki havuz üzerinden yönetilir ve otomatik iade edilir.
- **Tarih Formatlama Normalizasyonu:** ISO 8601 ve Türkçe/Avrupa tarih dizgileri veritabanı standartlarına dönüştürülür.

---

## Proje Yapısı ve Modüller

```text
├── core/
│   ├── config.py                # Merkezi zaman aşımı ve yol ayarları
│   ├── list_news_interactive.py # İnteraktif haber arama CLI modülü
│   └── web_crawler.py           # Tarayıcı engine, link keşfi, 2 aşamalı kazıma
├── db/
│   ├── database.py              # PostgreSQL Singleton ThreadedConnectionPool & Context Manager
│   ├── repository.py            # Veritabanı sorguları ve UPSERT mantığı
│   └── schema.sql               # Veritabanı tablo ve indeks tanımları
├── docs/
│   ├── 01_web_scraping_ve_crawling.md         # Sistem mimarisi ve çalışma akış şeması
│   ├── 02_veritabani_ve_repository_pattern.md # Veritabanı ER şeması ve repository katmanı
│   ├── 03_python_clean_code_ve_best_practices.md # Core modülleri ve kazıma algoritması
│   └── 04_proje_kod_incelemesi_ve_iyilestirmeler.md # Testler ve kurulum rehberi
├── tests/
│   ├── debug_xpath.py           # Canlı URL XPath test aracı
│   └── test_fallback.py         # 2 aşamalı veri çıkarma otomatik doğrulama testi
├── main.py                      # Ana CLI giriş noktası
├── requirements.txt             # Proje bağımlılıkları
└── .env.example                 # Çevre değişkenleri şablonu
```

---

## Hızlı Başlangıç

1. **Bağımlılıkları Yükleyin:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Çevre Değişkenlerini Ayarlayın:**
   `.env.example` dosyasını kopyalayarak `.env` oluşturun:
   ```text
   DATABASE_URL=postgresql://kullanici:sifre@localhost:5432/veritabani_adi
   ```

3. **Veritabanı Tablolarını Oluşturun:**
   `db/schema.sql` SQL betiğini PostgreSQL üzerinde çalıştırın.

4. **Web Crawler'ı Çalıştırın:**
   ```bash
   python main.py webcrawler
   ```

5. **Kayıtlı Haberleri Sorgulayın:**
   ```bash
   python main.py listnews
   ```

---

## Detaylı Dokümantasyon

Projenin tüm modülleri, mimari akış şemaları ve veritabanı tasarımı hakkında detaylı bilgi için `docs/` klasöründeki dokümanları inceleyebilirsiniz:

1. [Sistem Mimarisi ve Akış Şeması](file:///c:/Projects/web-crawling/docs/01_web_scraping_ve_crawling.md)
2. [Veritabanı Mimarisi ve ER Şeması](file:///c:/Projects/web-crawling/docs/02_veritabani_ve_repository_pattern.md)
3. [Core Modülleri ve Kazıma Algoritması](file:///c:/Projects/web-crawling/docs/03_python_clean_code_ve_best_practices.md)
4. [Testler ve Kurulum Rehberi](file:///c:/Projects/web-crawling/docs/04_proje_kod_incelemesi_ve_iyilestirmeler.md)