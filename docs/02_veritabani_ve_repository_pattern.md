# Veritabanı Mimarisi ve Repository Katmanı

Bu doküman, PostgreSQL veritabanı şemasını, tablolar arası ilişkileri, bağlantı havuzu (Connection Pool) mimarisini ve Repository veri erişim kalıbını açıklamaktadır.

---

## 1. Veritabanı Varlık-İlişki Şeması (ER Diagram)

Veritabanı tasarımı 5 ana tablodan oluşur. `domains` tablosu ana birleşme noktasıdır.

```mermaid
erDiagram
    domains ||--o{ urls : "1-N (Kategoriler/URL'ler)"
    domains ||--o| domain_xpaths : "1-1 (Kazıma Kuralları)"
    domains ||--o{ news : "1-N (Haberler)"
    urls ||--o{ news : "1-N (Sayfadan Çıkan Haberler)"
    domains ||--o{ error_logs : "1-N (Tarama Hataları)"
    urls ||--o{ error_logs : "1-N (Hata Oluşan Sayfa)"

    domains {
        int id PK
        varchar name
        timestamp created_at
    }

    urls {
        int id PK
        int domain_id FK
        varchar url
        timestamp created_at
    }

    domain_xpaths {
        int id PK
        int domain_id FK
        varchar news_url_list
        varchar title
        varchar spot
        varchar content_body
        varchar image_url
        varchar news_date
    }

    news {
        int id PK
        int domain_id FK
        int url_id FK
        text title
        text spot
        text content
        varchar news_url UK
        timestamp news_date
        timestamp updated_at
        timestamp created_at
    }

    error_logs {
        int id PK
        int domain_id FK
        int url_id FK
        varchar news_url
        text issue
        timestamp created_at
    }
```

---

## 2. Tablo Tanımları ve İş Kuralları

### 1. `domains` Tablosu
Taranacak web sitelerinin temel tanımlarını tutar.
- **İlişkiler:** `urls`, `domain_xpaths`, `news` ve `error_logs` tabloları ile bağlıdır.

### 2. `urls` Tablosu
Bir domaine ait taranacak ana/kategori URL adreslerini saklar (1-N ilişki).
- **Yabancı Anahtar:** `domain_id REFERENCES domains(id) ON DELETE CASCADE`. Domain silindiğinde ilişkili URL kayıtları otomatik temizlenir.

### 3. `domain_xpaths` Tablosu
Her siteye özel HTML ayrıştırma kurallarını (XPath) barındırır (1-1 ilişki).
- **Yabancı Anahtar:** `domain_id INT UNIQUE REFERENCES domains(id) ON DELETE CASCADE`.
- **Alanlar:** `news_url_list`, `title`, `spot`, `content_body`, `image_url`, `news_date`.

### 4. `news` Tablosu
Toplanan ve işlenen haber verilerini tutar.
- **Tekil İndeks:** `news_url VARCHAR(2048) UNIQUE NOT NULL`. Aynı haberin tekrar eklenmesini önler.
- **Yabancı Anahtarlar:** `domain_id` ve `url_id` alanlarında `ON DELETE SET NULL` kuralı geçerlidir. Domain silinse bile geçmiş haber verisi korunur.

### 5. `error_logs` Tablosu
Tarama esnasında veri eksikliği veya sayfa çekme hatası yaşanan durumları kaydeder.
- **Yabancı Anahtarlar:** `ON DELETE CASCADE` ile domain veya URL silindiğinde loglar da silinir.

---

## 3. Bağlantı Havuzu Yönetimi (db/database.py)

Uygulama, her sorguda yeniden TCP bağlantısı açmak yerine `psycopg2.pool.ThreadedConnectionPool` ile bağlantı havuzu kullanır.

```python
import os
import psycopg2
from psycopg2 import pool
from contextlib import contextmanager
from dotenv import load_dotenv

load_dotenv()

_connection_pool = None

def init_connection_pool(minconn=1, maxconn=10):
    global _connection_pool
    if _connection_pool is None or _connection_pool.closed:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise ValueError("[HATA] .env dosyasında 'DATABASE_URL' tanımlanmamış.")
        _connection_pool = pool.ThreadedConnectionPool(minconn, maxconn, dsn=database_url)
    return _connection_pool

@contextmanager
def get_db_connection():
    global _connection_pool
    if _connection_pool is None or _connection_pool.closed:
        init_connection_pool()

    conn = _connection_pool.getconn()
    try:
        yield conn
    finally:
        if _connection_pool and not _connection_pool.closed:
            _connection_pool.putconn(conn)

def close_connection_pool():
    global _connection_pool
    if _connection_pool and not _connection_pool.closed:
        _connection_pool.closeall()
        _connection_pool = None
```

- `@contextmanager` decorator'ü sayesinde `with get_db_connection() as conn:` bloğu tamamlandığında veritabanı bağlantısı otomatik olarak havuza iade edilir.

---

## 4. Repository Katmanı ve UPSERT Mantığı (db/repository.py)

`db/repository.py` dosyası veritabanı sorgularını soyutlayarak iş mantığından ayırır.

### Aktif Sitelerin ve Kuralların Çekilmesi (`get_active_sites_from_db`)
`domains`, `urls` ve `domain_xpaths` tablolarını `JOIN` sorgusu ile birleştirerek tarama konfigürasyonunu nesne yapısında döndürür.

### Mükerrer Veri Engelleyici UPSERT Yapısı (`save_news_to_db`)
Veritabanına haber kaydederken `ON CONFLICT (news_url) DO UPDATE` (UPSERT) yapısı kullanılır:

```sql
INSERT INTO news (domain_id, url_id, title, spot, content, news_url, news_date, updated_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
ON CONFLICT (news_url) 
DO UPDATE SET 
    domain_id = EXCLUDED.domain_id,
    url_id = EXCLUDED.url_id,
    title = EXCLUDED.title,
    spot = EXCLUDED.spot,
    content = EXCLUDED.content,
    news_date = EXCLUDED.news_date,
    updated_at = CURRENT_TIMESTAMP;
```

Bu yapı sayesinde aynı URL tekrar taranırsa duplike kayıt oluşturulmaz; var olan kaydın başlığı, içeriği ve güncelleme zamanı yenilenir.

### Hata Kaydı (`save_errors_to_db`)
Başarısız olan veya veri eksikliği bulunan haber linkleri `error_logs` tablosuna aktarılır.
