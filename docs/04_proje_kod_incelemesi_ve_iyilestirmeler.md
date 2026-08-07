# Testler ve Yardımcı Bileşenler

Bu doküman, projede bulunan doğrulama testlerini, hata ayıklama (debug) araçlarını ve çevre konfigürasyonlarını açıklamaktadır.

---

## 1. XPath Hata Ayıklama Modülü (tests/debug_xpath.py)

`tests/debug_xpath.py` dosyası, veritabanındaki aktif web sitelerinin canlı URL'lerine ağ isteği atarak, tanımlı XPath kurallarının ve genel HTML kalıplarının eşleşme sayılarını test eder.

### Test Akış Şeması

```mermaid
flowchart TD
    A[get_active_sites_from_db] --> B{Aktif Site Var mı?}
    B -->|Hayır| C[Uyarı Ver ve Çık]
    B -->|Evet| D[Site URL'ine GET İsteği At]
    
    D --> E{Status Code == 200?}
    E -->|Hayır| F[Sayfa Çekilemedi Hatası]
    E -->|Evet| G[HTML Ağacı Oluştur lxml]
    
    G --> H[DB'deki Özel XPath'leri Test Et]
    G --> I[Genel XPath Kalıplarını Test Et]
    
    H --> J[Eşleşme Sayılarını Konsola Yazdır]
    I --> J
```

### Genel Test Kalıpları (GENERAL_XPATHS)

Canlı sayfada konteyner veya haber elemanı ararken denenen varsayılan desenler:

```python
GENERAL_XPATHS = [
    "//article",
    "//div[contains(@class, 'hbBox')]",
    "//div[contains(@class, 'news')]",
    "//div[contains(@class, 'card')]",
    "//li[contains(@class, 'item')]",
    "//a[contains(@class, 'title')]",
    "//h2/a",
    "//h3/a",
]
```

### Çalıştırma Komutu

```bash
python tests/debug_xpath.py
```

---

## 2. Fallback Mekanizması Otomatik Testi (tests/test_fallback.py)

`tests/test_fallback.py` dosyası, `WebCrawler` sınıfının 2 aşamalı veri çıkarma mantığını (Tier-1 DB XPath -> Tier-2 Meta Fallback) sahte (mock) HTML girdileri ile test eder.

```mermaid
flowchart LR
    subgraph Senaryo 1: DB XPath Önceliği
        A1[HTML + DB XPath] --> B1[_extract_field_with_fallback]
        B1 --> C1[DB Kuralı Çalıştı Doğrulaması assert]
    end

    subgraph Senaryo 2: Hatalı DB XPath & Fallback
        A2[HTML + Hatalı DB XPath] --> B2[_extract_field_with_fallback]
        B2 --> C2[Meta Tag Fallback Çalıştı Doğrulaması assert]
    end
```

### Test Senaryoları

1. **Senaryo 1 (DB Kuralı Önceliği):** Veritabanında geçerli bir XPath kuralı tanımlandığında, sistemin meta etiketler yerine doğrudan DB kuralındaki veriyi çekip çekmediği doğrulanır.
2. **Senaryo 2 (Hatalı/Bozuk DB Kuralında Fallback):** Veritabanındaki XPath kuralı bozuk sözdizimine (`//invalid[xpath///syntax!!`) sahip olduğunda veya sayfada eşleşmediğinde, sistemin çökmeden B Planı olan OpenGraph meta etiketlerine geçip geçmediği doğrulanır.

### Çalıştırma Komutu

```bash
python tests/test_fallback.py
```

---

## 3. Bağımlılıklar ve Çevre Konfigürasyonu

### Proje Bağımlılıkları (requirements.txt)

Projenin çalışması için gerekli kütüphaneler:

```text
requests==2.31.0
lxml==5.1.0
psycopg2-binary==2.9.9
python-dotenv==1.0.1
```

| Kütüphane | Kullanım Amacı |
| :--- | :--- |
| **`requests`** | HTTP isteklerinin yönetimi ve Session kalıcılığı. |
| **`lxml`** | C tabanlı hızlı HTML parsing ve XPath sorgulamaları. |
| **`psycopg2-binary`** | PostgreSQL veritabanı sürücüsü ve bağlantı havuzu. |
| **`python-dotenv`** | `.env` dosyasındaki çevre değişkenlerinin okunması. |

---

## 4. Kurulum ve Çalıştırma Adımları

1. **Gerekli paketleri yükleyin:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Çevre değişkenlerini yapılandırın:**
   Kök dizinde `.env` dosyası oluşturun:
   ```text
   DATABASE_URL=postgresql://kullanici:sifre@localhost:5432/veritabani_adi
   ```

3. **Veritabanı tablosunu hazırlayın:**
   `db/schema.sql` dosyasını PostgreSQL veritabanınızda çalıştırın.

4. **Tarayıcıyı başlatın:**
   ```bash
   python main.py webcrawler
   ```

5. **Kayıtlı haberleri arayın:**
   ```bash
   python main.py listnews
   ```
