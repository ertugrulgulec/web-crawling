# Proje Kod İncelemesi (Code Review) ve İyileştirme Raporu

Bu doküman, **`news-scraper`** projesindeki mevcut kod yapısının detaylı teknik analizini, tespit edilen kritik hataları ve projenin mevcut kapsamını genişletmeden yapılabilecek kod iyileştirme tavsiyelerini içerir.

---

## 1. Genel Değerlendirme ve Övgüler 👏

Staj seviyesindeki bir geliştirici için projenin genel kurgusu ve mimarisi **takdire şayandır**:
* **Dinamik Mimari:** Kazıma kurallarının kod içine gömülmesi yerine PostgreSQL veritabanından çekilmesi (Domain-Driven / Config-Driven tasarım).
* **Idempotent Veritabanı:** `ON CONFLICT (news_url) DO UPDATE` (UPSERT) yapısının doğru kurgulanması.
* **Separation of Concerns:** Kodun `core`, `db` ve `tests` şeklinde mantıksal modüllere bölünmesi.
* **Çoklu Katman Seçici:** Meta etiketlere öncelik verip, ardından fallback XPath kurallarına geçiş mantığı.

---

## 2. Ciddi Hatalar ve Düzeltilmesi Gereken Alanlar ⚠️

### 🔴 1. `db/repository.py` Dosyasındaki Mükerrer (Duplicate) Fonksiyon Tanımı
* **Konum:** `db/repository.py` (Satır 4-46 ve Satır 49-91)
* **Hata:** `get_active_sites_from_db()` fonksiyonu iki defa yazılmıştır. Python aynı isimdeki ikinci fonksiyonu sessizce birincinin üzerine yazar (override eder).
* **Çözüm:** Birinci blok silinmeli, tek ve temiz bir `get_active_sites_from_db` fonksiyonu bırakılmalıdır.

---

### 🟡 2. Sessiz İstisna Yutma (Silent Exception Swallowing)
* **Konum:** `core/web_crawler.py` (Satır 230-231)
* **Hata:**
  ```python
  except Exception:
      return None
  ```
  Buradaki genel `except Exception:` bloğu, kodda oluşabilecek yazım hatalarını (AttributeError, TypeError) veya parse hatalarını gizler. Neden `None` döndüğünü anlamak zorlaşır.
* **Çözüm:** İstisna türü spesifikleştirilmeli veya en azından hata print/log ile yazdırılmalıdır.

---

### 🟡 3. Manuel Veritabanı Bağlantısı Yönetimi
* **Konum:** `db/repository.py` ve `core/list_news_interactive.py`
* **Hata:** `conn = get_db_connection()`, `cursor = conn.cursor()` ve `try...finally: cursor.close(); conn.close()` kalıbı her fonksiyonda elle yazılmıştır.
* **Çözüm:** Python'ın `with` yapısı (Context Manager) kullanılmalıdır. Böylece bağlantı ve cursor kapatma işlemi otomatik ve güvenli hale gelir.

---

### 🟢 4. Gereksiz Boş Sınıf Metodu (Clean Code)
* **Konum:** `core/list_news_interactive.py` (Satır 6-7)
* **Hata:**
  ```python
  def __init__(self):
      pass
  ```
  Herhangi bir durum (state) tutmayan bir sınıf için boş `__init__` yazmaya gerek yoktur.

---

## 3. Kod İyileştirme Örnekleri (Refactoring)

### 🛠️ İyileştirilmiş `db/repository.py` Yapısı:

```python
from db.database import get_db_connection

def get_active_sites_from_db():
    """
    Veritabanındaki domains, urls ve domain_xpaths tablolarını birleştirerek 
    taranacak sitelerin detaylarını ve kazıma kurallarını döndürür.
    """
    query = """
        SELECT d.id AS domain_id, d.name, u.id AS url_id, u.url, 
               x.news_url_list, x.title, x.spot, x.content_body, x.image_url, x.news_date
        FROM domains d
        JOIN urls u ON d.id = u.domain_id
        LEFT JOIN domain_xpaths x ON d.id = x.domain_id;
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()
                
                sites = []
                for row in rows:
                    domain_id, name, url_id, url, news_url_list, title, spot, content_body, image_url, news_date = row
                    sites.append({
                        "domain_id": domain_id,
                        "url_id": url_id,
                        "name": name,
                        "url": url,
                        "xpaths": {
                            "news_url_list": news_url_list,
                            "title": title,
                            "spot": spot,
                            "content_body": content_body,
                            "image_url": image_url,
                            "news_date": news_date
                        }
                    })
                return sites
    except Exception as e:
        print(f"[HATA] Siteler veritabanından çekilirken hata oluştu: {e}")
        return []
```

---

## 4. Stajyerlikten Junior/Mid Seviyeye Geçiş Yol Haritası 🚀

1. **ÖÖK (Nesne Yönelimli Programlama / OOP) Prensiplerini Uygula:** Sınıfları sadece fonksiyon torbası olarak değil, durumu (state) yönetmek için kullan.
2. **Standardize Logging Kullan:** Projede `print()` yerine `import logging` modülüne geç.
3. **Type Hinting (Tip İpuçları) Ekle:** Fonksiyon parametrelerine ve dönüş tiplerine tipleri ekle (Ör: `def openwl_site(self, site_config: dict) -> tuple[list, list]:`).
4. **Mülakat Hazırlığı:** Dokümantasyon klasöründeki (`docs/01_...`, `docs/02_...`, `docs/03_...`) mülakat sorularını düzenli tekrar et!
