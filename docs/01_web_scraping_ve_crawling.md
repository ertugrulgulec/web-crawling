# Web Scraping & Web Crawling Mülakat Rehberi

Bu doküman, projede uyguladığın **Web Crawling ve Scraping** teknikleri üzerinden mülakatlarda karşına çıkabilecek teorik ve pratik konuları, soru-cevapları ve best practice (en iyi uygulama) yöntemlerini içerir.

---

## 1. Temel Kavramlar: Web Scraping vs. Web Crawling

| Kavram | Tanım | Örnek Senaryo |
| :--- | :--- | :--- |
| **Web Crawling (Örümcek / Tarama)** | İnternetteki veya belirli bir sitedeki bağlantıları (linkleri) otomatik olarak takip ederek siteleri haritalandırma ve link toplama işlemidir. | Google Bot'un siteleri gezmesi, projenin `openwl_site` metodunda ana sayfadaki haber linklerini toplaması. |
| **Web Scraping (Kazıma / Çekme)** | Belirli bir web sayfasındaki spesifik verileri (başlık, metin, fiyat, görsel vb.) HTML yapısından ayrıştırıp (parse edip) çıkarma işlemidir. | Projedeki `_extract_from_detail` metodunun haber sayfasından başlık, özet ve tarihi çekmesi. |

---

## 2. HTML Parsing: XPath vs. CSS Selectors vs. BeautifulSoup vs. lxml

Projede **`lxml`** ve **`XPath`** kullandın. Mülakatlarda bu tercihlerin nedeni ve alternatifleriyle kıyaslaması sıkça sorulur.

### Neden `lxml` ve `XPath`?
1. **Performans (C Bağlantısı):** `lxml`, C dilinde yazılmış `libxml2` kütüphanesinin Python binding'idir. `BeautifulSoup` gibi saf Python kütüphanelerine kıyasla çok daha hızlı parse eder.
2. **XPath Esnekliği:** XPath, sadece aşağı doğru değil (parent-to-child), yukarı doğru (child-to-parent), kardeş elementlere (sibling) ve metin içeriğine göre arama yapmaya izin verir (ör: `//meta[@property='og:title']/@content`).

### Karşılaştırma Tablosu

| Özellik | `lxml` (XPath) | `BeautifulSoup` | `Selenium` / `Playwright` |
| :--- | :--- | :--- | :--- |
| **Hız** | 🚀 Çok Hızlı (C tabanlı) | 🐢 Yavaş/Orta (Python) | 🐢🐢 Yavaş (Tarayıcı çalıştırır) |
| **Kullanım Kolaylığı** | Orta (XPath öğrenmek gerekir) | Çok Kolay | Kolay |
| **Dynamic Content (JS)** | ❌ Çalıştırmaz | ❌ Çalıştırmaz | ✅ JavaScript çalıştırır |

---

## 3. Mülakatlarda Çıkabilecek Soru ve Cevaplar

### S1: Statik HTML kazıma ile Dinamik (JavaScript/React/Vue) içerik kazıma arasındaki fark nedir?
**Cevap:**
* **Statik Kazıma (`requests` + `lxml`):** Sunucu hazır HTML döndürür. `requests` paketi ile HTTP GET atıp gelen HTML yanıtını ayrıştırırız. Hızlı ve hafiftir.
* **Dinamik Kazıma (`Playwright` / `Selenium` / Network API Reverse Engineering):** İçerik istemci tarafında (Client-Side Rendering) JS ile yükleniyorsa, ilk HTTP yanıtında veri bulunmaz. Ya headless bir tarayıcı otomasyonu kullanılır ya da tarayıcının ağ hareketleri (Network Tab) incelenerek arkaplandaki JSON REST API adresi bulunur.

### S2: Web kazıma yaparken engel (Block/Captcha/Rate Limit) yememek için nelere dikkat edilmelidir?
**Cevap:**
1. **User-Agent & Headers:** İsteğin tarayıcıdan geldiğini göstermek için gerçekçi `User-Agent`, `Accept-Language`, `Referer` başlıkları eklenmelidir.
2. **Request Rate (Gecikme/Delay):** Peş peşe binlerce istek atmak sunucuyu çökertebilir (DoS) veya IP engeline yol açar. İstekler arasına `time.sleep()` veya dinamik bekleme süreleri konmalıdır.
3. **Proxy Rotasyonu:** Farklı IP adresleri kullanarak yük dağıtılmalıdır.
4. **Robots.txt Kuralları:** Sitenin izin verdiği/yasakladığı yollara uyulmalıdır.

### S3: Bir web crawler'da "Infinite Loop" (Sonsuz Döngü) engellemek için ne yapılır?
**Cevap:**
* Ziyaret edilen URL'ler bir **HashSet / Set** veriyapısında tutulur (Örnek projede: `valid_links = set()`).
* URL normalize edilir (büyük/küçük harf, query parametreleri, trailing slash `/` temizliği).
* Tarama derinliği (`max_depth`) sınırı konur.

---

## 4. Projedeki Web Scraping Best Practice'leri ve Eksikler

### ✅ Yapılan Doğru Yöntemler:
* `requests.Session()` kullanarak bağlantı nesnesini yeniden kullanmak (Keep-Alive TCP bağlantıları sağlar, performansı artırır).
* Veritabanında dinamik XPath kuralları tutarak kod değiştirmeden yeni site ekleme imkanı sağlamak.
* Meta etiketlerine (`og:title`, `og:description`) öncelik verip, yoksa fallback XPath seçicilerine düşmek (Evrensel kazıma stratejisi).

### 💡 İyileştirme Fırsatları:
* Gecikme (Throttling / Delay) eklenmeli (Her haber detayında sunucuya yük bindirmemek için 0.5-1 sn beklenmeli).
* `urlparse` ile link eşleştirme kontrolü daha katı yapılabilir.
