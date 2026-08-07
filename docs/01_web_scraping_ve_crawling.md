# Sistem Mimarisi ve Web Tarama Akışı

Bu doküman, haber web scraping ve crawling sisteminin genel mimarisini, bileşenler arası veri akışını ve komut satırı arayüzü (CLI) mantığını detaylandırmaktadır.

---

## 1. Genel Mimari ve Çalışma Prensibi

Sistem, PostgreSQL veritabanında tanımlı olan aktif web sitelerini ve bunlara ait tarama kurallarını (XPath) dinamik olarak okur, ilgili web sitelerindeki haber linklerini keşfeder, haber detaylarını 2 aşamalı esnek bir veri çıkarma stratejisi ile toplar ve veritabanına kaydeder.

```mermaid
flowchart TD
    A[main.py CLI Giriş] -->|webcrawler| B[WebCrawler Core]
    A -->|listnews| C[ListNewsInteractive CLI]
    
    B --> D[db/repository.py get_active_sites_from_db]
    D --> E[(PostgreSQL Veritabanı)]
    
    B --> F[openwl_site - Hedef Sayfaya Bağlanma]
    F --> G[Link Keşfi & Domain Doğrulama]
    G --> H[Detay Sayfası İsteği]
    
    H --> I{2 Aşamalı Veri Çıkarma}
    I -->|Aşama 1: DB XPath| J[Veritabanı Kuralları]
    I -->|Aşama 2: Fallback| K[Evrensel Meta / HTML Kuralları]
    
    J --> L[Normalizasyon & Doğrulama]
    K --> L
    
    L --> M[save_news_to_db UPSERT]
    L --> N[save_errors_to_db Loglama]
    
    M --> E
    N --> E
```

---

## 2. Sistem Bileşenleri

Sistem 3 ana katmandan oluşmaktadır:

| Katman | Modüller | Görevi |
| :--- | :--- | :--- |
| **Giriş ve CLI** | `main.py` | Kullanıcı komutlarını kabul eder, ilgili servisi başlatır ve işlem bitiminde havuz bağlantılarını temiz kapatır. |
| **İş Mantığı (Core)** | `core/web_crawler.py`<br>`core/list_news_interactive.py`<br>`core/config.py` | Ağ isteklerinin yönetimi, HTML parse etme, link keşfi, veri çıkarma, tarih normalizasyonu ve haber arama işlerini yürütür. |
| **Veri Katmanı (DB)** | `db/database.py`<br>`db/repository.py`<br>`db/schema.sql` | PostgreSQL bağlantı havuzu yönetimi (ThreadedConnectionPool), SQL sorguları ve veri kalıcılığını (UPSERT) sağlar. |

---

## 3. Komut Satırı Arayüzü (main.py)

`main.py` dosyası projenin tek çalışma noktasıdır. `sys.argv` parametrelerini okuyarak istemci isteğini yönlendirir.

### Akış Diyagramı

```mermaid
sequenceDiagram
    autonumber
    actor User as Kullanıcı
    participant Main as main.py
    participant Crawler as WebCrawler
    participant Lister as ListNewsInteractive
    participant DB as ConnectionPool

    User->>Main: python main.py <komut>
    alt komut == 'webcrawler'
        Main->>Crawler: WebCrawler().start_crawling()
        Crawler-->>Main: İşlem Tamamlandı
    else komut == 'listnews'
        Main->>Lister: ListNewsInteractive().list_news_interactive()
        Lister-->>Main: İşlem Tamamlandı
    end
    Main->>DB: close_connection_pool()
```

### Kullanılabilir Komutlar

1. **Web Crawler Modu:**
```bash
python main.py webcrawler
```
Veritabanındaki tüm aktif siteleri sırasıyla tarar, haberleri çıkarır ve PostgreSQL'e işler.

2. **İnteraktif Haber Listeleme Modu:**
```bash
python main.py listnews
```
Kullanıcıdan domain bilgisi alarak veritabanında arama yapar ve bulunan haberleri konsola yazdırır.

---

## 4. Merkezi Konfigürasyon (core/config.py)

Projedeki sabit zaman aşımı değerleri ve dosya yolları `core/config.py` içerisinde merkezi olarak yönetilir:

```python
ERRORS_JSON_PATH = "data/errors.json"

DEFAULT_REQUEST_TIMEOUT = 10
DEFAULT_DETAIL_TIMEOUT = 15
```

- `DEFAULT_REQUEST_TIMEOUT`: Ana sayfa/kategori taranırken uygulanacak maksimum ağ bekleme süresi (saniye).
- `DEFAULT_DETAIL_TIMEOUT`: Haber detay sayfaları çekilirken uygulanacak maksimum ağ bekleme süresi (saniye).
