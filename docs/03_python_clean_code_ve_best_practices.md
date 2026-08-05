# Python Clean Code & Best Practices Mülakat Rehberi

Bu doküman, projede uyguladığın ve yazılım sektöründe junior/mid seviye geliştiricilerden beklenen **Python standartları, temiz kod ilkeleri ve hata yönetimi** konularını içerir.

---

## 1. Python Context Manager (`with` Bildirimi)

Python'da dosya açma, veritabanı bağlantısı kurma gibi kaynak yönetimi gerektiren durumlarda `with` yapısı (Context Manager) kullanılır.

### Kötü Kullanım (Manuel Açma/Kapama):
```python
conn = get_db_connection()
cursor = conn.cursor()
try:
    cursor.execute("SELECT ...")
finally:
    cursor.close() # Unutulabilir veya arada exception olursa çalışmayabilir
    conn.close()
```

### Temiz Kullanım (Context Manager ile):
```python
with get_db_connection() as conn:
    with conn.cursor() as cursor:
        cursor.execute("SELECT ...")
        # Otomatik olarak close edilir ve exception durumunda rollback yapılır!
```

---

## 2. Hata Yönetimi (Exception Handling) ve İstisna Yutma (Swallowing)

Yazılım geliştirmede en sık yapılan hatalardan biri "Exception Swallowing" (İstisnaları Yutma) işlemidir.

### Hatalı Örnek (Projedeki `_extract_from_detail` metodu):
```python
try:
    # Kodlar...
except Exception:
    return None  # Hatanın Ne olduğunu bilmeden gizler! (SyntaxError veya AttributeError bile gelse yutar)
```

### Doğru Örnek (Spesifik Exception & Logging):
```python
import logging

try:
    res = self.session.get(news_url, timeout=self.detail_timeout)
    res.raise_for_status()
except requests.RequestException as e:
    logging.warning(f"Ağ hatası [{news_url}]: {e}")
    return None
except Exception as e:
    logging.error(f"Beklenmeyen ayrıştırma hatası [{news_url}]: {e}", exc_info=True)
    return None
```

---

## 3. Güvenlik ve Hassas Veri Yönetimi (`.env`)

Projende veritabanı şifresi ve URL adresini `.env` dosyasında tutup `python-dotenv` ile okudun.

* **Neden Önemli?** Veritabanı kullanıcı adı ve şifreleri koda harcalanırsa (hardcoded) GitHub'a push edildiğinde güvenlik ihlali yaşanır.
* **Best Practice:** `.env` dosyası kesinlikle `.gitignore` içerisinde yer almalı; yerine örnek değerlerin olduğu `.env.example` dosyası repoda tutulmalıdır.

---

## 4. Mülakatlarda Çıkabilecek Soru ve Cevaplar

### S1: Python'da `print()` yerine neden `logging` modülü kullanılmalıdır?
**Cevap:**
1. **Seviyelendirme (Levels):** `logging` modülü mesajları `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` seviyelerine ayırır. Canlı ortamda (Production) sadece `ERROR` seviyesi açılabilir.
2. **Çıktı Hedefleri (Handlers):** Loglar hem konsola hem de dosyaya veya uzak bir log sunucusuna (ELK Stack, Datadog) eşzamanlı yönlendirilebilir.
3. **Zaman ve Format:** Otomatik olarak zaman damgası (timestamp), dosya adı ve satır numarası ekler.

### S2: Eşzamanlılık (Concurrency): `Threading` vs `Asyncio` vs `Multiprocessing` farkı nedir?
**Cevap:**
* **I/O Bound (Ağ/Web Kazıma işlemleri):** Sürenin çoğu sunucudan yanıt beklemekle geçer. `threading` veya `asyncio` tercih edilir.
  * `asyncio`: Tek bir thread üzerinde event loop ile binlerce ağ isteğini non-blocking olarak yönetir (En performanslısı).
  * `ThreadPoolExecutor`: Mevcut `requests` kodunu değiştirmeden çoklu thread ile aynı anda 5-10 sayfayı paralel çekmeyi sağlar.
* **CPU Bound (Yoğun Matematik/Görüntü İşleme):** Python GIL (Global Interpreter Lock) engeli nedeniyle birden fazla çekirdeği kullanmak için `multiprocessing` kullanılır.

### S3: PEP 8 nedir ve en temel kuralları nelerdir?
**Cevap:**
PEP 8, Python topluluğunun kabul ettiği resmi kod stil rehberidir.
* Değişken ve fonksiyon isimleri `snake_case` olmalıdır (`get_active_sites`).
* Sınıf isimleri `PascalCase` olmalıdır (`WebCrawler`).
* Sabit değerler (Constants) `UPPER_SNAKE_CASE` olmalıdır (`DEFAULT_REQUEST_TIMEOUT`).
* Girintileme 4 tab karakteri değil, 4 boşluk olmalıdır.
