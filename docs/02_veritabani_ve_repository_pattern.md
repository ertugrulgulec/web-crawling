# Veritabanı Mimarisi, Connection Pool ve Repository Pattern

Bu doküman, `news-scraper` sisteminin **PostgreSQL veritabanı şemasını**, **Threaded Connection Pool** mimarisini, **Repository Pattern** katmanını ve **UPSERT (İdempotent)** veri kayıt mekanizmasını detaylandırmaktadır.

---

## 1. Veritabanı Şeması ve İlişkisel Yapı

Sistem, ilişkisel PostgreSQL mimarisi üzerinde 5 temel tablodan oluşmaktadır:

```
┌─────────────┐       1 : N       ┌──────────────┐
│   domains   ├──────────────────►│     urls     │
└──────┬──────┘                   └──────────────┘
       │
       │ 1 : 1
       ▼
┌─────────────┐       1 : N       ┌──────────────┐
│domain_xpaths│                   │     news     │
└─────────────┘                   └──────────────┘
                                         ▲
                                         │ 1 : N
                                  ┌──────┴───────┐
                                  │  error_logs  │
                                  └──────────────┘
```

### Tablo Tanımları ve Sorumlulukları:

1. **`domains` Tablosu:** Taranacak ana web sitelerinin tanımlarını tutar (Örn: `BBC`, `TRT Haber`).
2. **`urls` Tablosu:** Her domaine ait taranacak hedef kategori/alt URL adreslerini tutar (`domain_id` foreign key ile `domains` tablosuna bağlıdır, `ON DELETE CASCADE`).
3. **`domain_xpaths` Tablosu:** İlgili domain için haber detaylarını çekmekte kullanılacak özel XPath kurallarını barındırır (`domain_id INT UNIQUE` ile `domains` tablosuna 1-1 bağlıdır).
4. **`news` Tablosu:** Başarıyla taranan haber detaylarının (başlık, özet, içerik, haber linki, yayın tarihi vb.) saklandığı ana tablodur.
   * `news_url VARCHAR(1000) UNIQUE NOT NULL` kısıtlamasına sahiptir.
   * `domain_id` ve `url_id` silindiğinde haber geçmişinin kaybolmaması için `ON DELETE SET NULL` uygulanmıştır.
5. **`error_logs` Tablosu:** Tarama esnasında hata alan veya içeriği eksik dönen URL'lerin loglandığı tablodur.

---

## 2. Singleton Connection Pool Mimarisi (`db/database.py`)

Veritabanı bağlantı sürecinde performans kaybını önlemek amacıyla **`psycopg2.pool.ThreadedConnectionPool`** tabanlı bağlantı havuzu yapısı kurulmuştur:

* **Bağlantı Maliyetinin Sıfırlanması:** Her sorguda yeniden TCP bağlantısı açmak yerine, uygulama başlatıldığında havuz oluşturulur (`minconn=1`, `maxconn=10`).
* **Thread Safety:** Çoklu iş parçacığı ve eşzamanlı işlemler için thread-safe bağlantı havuzu kullanılır.
* **Bağlantı İadesi (Context Manager):** `@contextmanager` decorator'ü ile yazılan `get_db_connection()` fonksiyonu, bağlantıyı havuzdan ödünç alır ve işlem bittiğinde `finally` bloğunda havuza iade eder.
* **Uygulama Kapanış Temizliği:** `main.py` sonlandığında `close_connection_pool()` çağrılarak tüm açık bağlantılar güvenle kapatılır.

```python
# db/database.py Bağlantı Örneği
with get_db_connection() as conn:
    with conn.cursor() as cursor:
        cursor.execute("SELECT ...")
```

---

## 3. Repository Pattern Katmanı (`db/repository.py`)

SQL sorguları ve veritabanı operasyonları iş mantığından (Business Logic) tamamen ayrıştırılarak **Repository Pattern** uygulanmıştır.

### Katmanın Sağladığı Avantajlar:
* **Separation of Concerns:** `WebCrawler` sınıfı veritabanı sorgularının detaylarını bilmez; sadece `get_active_sites_from_db()`, `save_news_to_db()` ve `save_errors_to_db()` metodlarını çağırır.
* **Tek Noktadan Yönetim:** Veritabanı sorgularında veya tablo yapısında değişiklik yapıldığında sadece `db/repository.py` güncellenir.

---

## 4. UPSERT Mantığı ve İdempotent Veri Kaydı

Sistemin en kritik özelliklerinden biri **İdempotentlik (Idempotency)** prensibine göre tasarlanmış `UPSERT` sorgusudur:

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

### Nasıl Çalışır?
1. `news_url` alanı üzerinde `UNIQUE` kısıtlaması (index) bulunur.
2. Yeni bir haber tarandığında doğrudan `INSERT` edilir.
3. Eğer haber daha önce veritabanına eklenmişse `ON CONFLICT (news_url)` yakalanır.
4. Sistem hata fırlatmaz veya mükerrer satır oluşturmaz; `DO UPDATE SET` ile haberin içeriği, başlığı, tarihi ve `updated_at` damgası güncellenir.

---

## 5. Hata Loglama Mekanizması (`save_errors_to_db`)

Tarama sırasında eksik verisi olan (başlık, özet veya içerik barındırmayan) veya sayfasına ulaşılamayan linkler `error_logs` tablosuna aktarılır. Bu sayede hatalı siteler ve bozuk XPath kuralları sonradan analiz edilebilir.
