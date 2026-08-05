# Veritabanı Mimarisi & Repository Pattern Mülakat Rehberi

Bu doküman, projede oluşturduğun **PostgreSQL veritabanı şeması**, **Repository Pattern** tasarımı ve SQL mimarisi hakkındaki mülakat konularını kapsar.

---

## 1. Veritabanı İlişkileri & Şema Tasarımı

Projendeki ilişkisel yapı oldukça temiz kurgulanmıştır:

```
[domains] 1 --- N [urls]
   |                |
   1                N
   |                |
[domain_xpaths]    [news]
```

### Tablo İlişkileri ve İş Kuralları:
1. **`domains` -> `urls` (1 - N İlişkisi):** Bir domainin (ör: TRT Haber) birden fazla taranacak kategorisi/sub-linki (Gündem, Dünya, Ekonomi) olabilir.
   * `ON DELETE CASCADE`: Domain silinirse ona ait tüm URL'ler otomatik silinir.
2. **`domains` -> `domain_xpaths` (1 - 1 İlişkisi):** Her domain için yalnızca 1 set XPath kuralı tanımlanmıştır (`domain_id INT UNIQUE`).
3. **`news` Tablosu:**
   * `domain_id` ve `url_id` dış anahtarları (Foreign Key) ile haberin kaynağı izlenebilir.
   * `ON DELETE SET NULL`: Kaynak domain silinirse haber silinmez, ilişkisi `NULL` yapılır (Veri kaybını önler).

---

## 2. UPSERT Mantığı ve Idempotency (İdempotentlik)

Projedeki en kritik SQL mimarisi `ON CONFLICT (news_url) DO UPDATE` yapısıdır.

```sql
INSERT INTO news (domain_id, url_id, title, spot, content, news_url, news_date, updated_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
ON CONFLICT (news_url) 
DO UPDATE SET 
    title = EXCLUDED.title,
    spot = EXCLUDED.spot,
    content = EXCLUDED.content,
    updated_at = CURRENT_TIMESTAMP;
```

### Mülakatta Neden Önemlidir?
* **İdempotentlik (Idempotency):** Bir işlemin 1 kere de çalıştırılsa, 100 kere de çalıştırılsa sistemde aynı ve tutarlı durumu üretmesidir.
* **Duplike Kayıt Engelleme:** `news_url` üzerinde `UNIQUE` index olduğu için aynı haber tekrar taranırsa DB hata vermez veya mükerrer satır eklemez; var olan haberi günceller.

---

## 3. Repository Pattern Nedir?

Projede SQL sorgularını `db/repository.py` içerisine toplayarak **Repository Pattern** kullandın.

### Avantajları:
* **Separation of Concerns (Sorumlulukların Ayrılması):** `WebCrawler` veritabanının PostgreSQL mi yoksa MySQL mi olduğunu bilmek zorunda değildir. Sadece `save_news_to_db()` metodunu çağırır.
* **Bakım Kolaylığı:** SQL sorgusunda bir değişiklik gerektiğinde sadece `repository.py` dosyası güncellenir.
* **Test Edilebilirlik:** Unit test yazarken veritabanı fonksiyonları kolayca mock'lanabilir (taklit edilebilir).

---

## 4. Mülakatlarda Çıkabilecek Soru ve Cevaplar

### S1: SQL Transaction ve ACID prensipleri nedir? Projende nasıl uyguladın?
**Cevap:**
ACID; **Atomicity, Consistency, Isolation, Durability** ilkeleridir.
* Projedeki `save_news_to_db` fonksiyonunda 50 adet haber döngüde veritabanına eklenir.
* Hata çıkmazsa `conn.commit()` ile hepsi tek hamlede onaylanır (**Atomicity** - Ya hepsi kaydedilir ya hiçbiri).
* Herhangi bir adıma hata düşerse `except` bloğundaki `conn.rollback()` ile veritabanı işlem öncesi temiz durumuna geri döndürülür.

### S2: `ON DELETE CASCADE` ile `ON DELETE SET NULL` arasındaki fark nedir? Ne zaman hangisi tercih edilir?
**Cevap:**
* **CASCADE:** Ana tablo verisi silindiğinde çocuk tablodaki bağımlı verilerin de silinmesini sağlar. (Ör: Domain silinirse ona ait `error_logs` silinebilir).
* **SET NULL:** Ana tablo verisi silindiğinde çocuk tablodaki Foreign Key alanını `NULL` yapar. (Ör: Domain silinse bile haber geçmişi ve verisi saklanmak isteniyorsa haber silinmez, domain_id `NULL` olur).

### S3: İndeks (Index) nedir? Projede neden indeks kullandın?
**Cevap:**
* İndeksler veritabanında arama sorgularını (WHERE, JOIN, ORDER BY) hızlandıran B-Tree veri yapılarıdır.
* Projede `news_url` üzerinde UNIQUE index, `domain_id` ve `url_id` üzerinde standart indeksler oluşturuldu.
* İndeks olmadan veritabanı tüm tabloyu baştan sona tarar (Full Table Scan). İndeks ile hedef satıra `O(log N)` karmaşıklıkta doğrudan erişilir.

### S4: Connection Pool (Bağlantı Havuzu) nedir? Projedeki `get_db_connection()` nasıl geliştirilebilir?
**Cevap:**
* Her veritabanı isteğinde yeni bir TCP bağlantısı açıp kapatmak yüksek maliyetlidir (handshake, yetkilendirme).
* **Connection Pool**, önceden açılmış hazır veritabanı bağlantılarını bir havuzda tutar ve ihtiyaç duyulduğunda uygulamaya ödünç verir.
* Projede `psycopg2.pool.ThreadedConnectionPool` kullanılarak veritabanı bağlantı havuzu (`db/database.py`) kurulmuş, bağlantı açıp kapatma maliyeti sıfırlanmış ve `with get_db_connection() as conn:` context manager yapısı ile otomatik iade sistemi sağlanmıştır.
