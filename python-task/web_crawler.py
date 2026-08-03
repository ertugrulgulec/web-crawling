import json
import requests
from urllib.parse import urljoin
from lxml import html
from datetime import datetime

class WebCrawler:
    """
    Web sitelerini taramak, sayfalardaki haber linklerini toplamak ve 
    ilgili haberlerin detaylarını (başlık, özet, içerik, tarih, görsel) 
    meta etiketleri veya evrensel seçiciler aracılığıyla çekmek için 
    tasarlanmış ana sınıftır.
    """

    # İstek atarken hedef sitelerin engellememesi için tarayıcı kimliği (User-Agent) 
    # ve dil/başlık ayarlarını içeren sabit sözlük.
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.google.com/"
    }

    def __init__(self, request_timeout=10, detail_timeout=8):
        """
        Sınıf ilk çağrıldığında (constructor) çalışır.
        Bağlantı zaman aşımı sürelerini belirler ve requests oturumunu (Session) 
        hazırlayarak sabit HEADERS değerlerini oturuma tanımlar.
        """
        self.request_timeout = request_timeout
        self.detail_timeout = detail_timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def crawl_site(self, site_config):
        """
        Verilen site yapılandırmasına (url, isim, xpath kuralları) göre 
        ana sayfaya bağlanır, akıllı filtreleme ile geçerli haber linklerini seçer 
        ve ilk 15 haberi detaylı tarama için sıraya koyar.
        """
        url = site_config["url"]
        site_name = site_config["name"]
        
        # Eğer konfigürasyon sözlüğünde xpaths tanımlanmamışsa boş sözlük atanır.
        xpaths = site_config.get("xpaths", {})

        print(f"\n[{site_name}] Siteye Giriliyor -> {url}")
        try:
            # Ana sayfaya HTTP GET isteği gönderilir
            response = self.session.get(url, timeout=self.request_timeout)
            if response.status_code != 200:
                print(f"[{site_name}] Bağlantı reddedildi! HTTP: {response.status_code}")
                return [], []
        except requests.RequestException as e:
            print(f"[{site_name}] Bağlantı hatası: {e}")
            return [], []

        # Gelen HTML içeriği lxml kütüphanesi ile işlenebilir ağaç yapısına dönüştürülür
        tree = html.fromstring(response.content)
        
        # Haber linklerini bulmak için XPath sorgusu alınır, yoksa varsayılan tüm 'href'ler taranır
        link_xpath = xpaths.get("news_url_list", "//a/@href")
        raw_links = tree.xpath(link_xpath)
        
        valid_links = set()
        for href in raw_links:
            # Göreceli linkler (relative URL) tam URL adresine dönüştürülür
            full_url = urljoin(url, str(href).strip())
            
            # --- AKILLI LİTRELEME MİMARİSİ ---
            # 1. Sosyal medya, reklam ve çöp uzantıları kesinlikle elenir
            ignorable = ["facebook", "twitter", "instagram", "youtube", "whatsapp", "javascript:", "mailto:", ".jpg", ".png", ".css", ".js"]
            if any(ign in full_url.lower() for ign in ignorable):
                continue
            
            # 2. Sadece ana sayfanın kendisi (örneğin sozcu.com.tr/) haber linki olarak alınmaz
            if full_url.rstrip("/") == url.rstrip("/"):
                continue

            # 3. Aynı domain içinde geçen ve menü/kategori olmayan derin linkler doğrudan kabul edilir
            # Bu sayede Sözcü, Habertürk, NTV gibi farklı URL yapısına sahip siteler takılmadan yakalanır
            if url.split("/")[2] in full_url:
                valid_links.add(full_url)

        print(f"[{site_name}] Toplam {len(valid_links)} link bulundu. Detaylar taranıyor...")

        success_list = []
        error_list = []

        # Süreci hızlandırmak ve test etmek amacıyla bulunan linklerin ilk 15 tanesi döngüye sokulur
        for idx, news_url in enumerate(list(valid_links)[:15], 1):
            article_data = self._extract_from_detail(news_url, xpaths)
            
            if article_data:
                # KRİTİK ŞART: Başlık, özet veya içerikten en az biri eksikse veri hatalı kabul edilir
                if not article_data.get("title") or not article_data.get("spot") or not article_data.get("content"):
                    
                    print(f"\n[EKSİK VERİ] Link: {news_url}")
                    print(f"Başlık Var Mı?: {bool(article_data.get('title'))} | Özet: {bool(article_data.get('spot'))} | Metin: {bool(article_data.get('content'))}")
                    
                    error_list.append({
                        "news_url": news_url,
                        "issue": "Eksik veri (Title, Spot veya Content bulunamadı)"
                    })
                else:
                    success_list.append(article_data)
            else:
                error_list.append({
                    "news_url": news_url,
                    "issue": "Sayfa içeriği çekilemedi veya boş döndü"
                })

        print(f"[{site_name}] {len(success_list)} Başarılı, {len(error_list)} Hatalı.")
        return success_list, error_list

    def _extract_from_detail(self, news_url, xpaths):
        """
        Haber detay sayfasına giderek arama motoru optimizasyonu (SEO) meta etiketleri 
        ve evrensel HTML nitelikleri üzerinden başlık, özet, görsel, tarih ve metin bilgilerini çeker.
        """
        try:
            res = self.session.get(news_url, timeout=self.detail_timeout)
            if res.status_code != 200:
                return None

            tree = html.fromstring(res.content)
            
            # Doğrudan meta etiketleri (OpenGraph, Twitter Card) kullanılarak veri güvenli şekilde çekilir
            title = self._get_xpath_text(tree, "//meta[@property='og:title']/@content | //meta[@name='twitter:title']/@content | //title/text()")
            spot = self._get_xpath_text(tree, "//meta[@property='og:description']/@content | //meta[@name='description']/@content")
            image_url = self._get_xpath_text(tree, "//meta[@property='og:image']/@content | //meta[@name='twitter:image']/@content")
            news_date = self._get_xpath_text(tree, "//meta[@property='article:published_time']/@content | //meta[@name='pubdate']/@content | //meta[@itemprop='datePublished']/@content")
            
            # Eğer haber tarihi sayfada bulunamazsa anlık sistem saati atanır
            if not news_date:
                news_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # İçerik metni için evrensel articleBody etiketleri veya paragraf (p) yapıları taranır
            paragraphs = tree.xpath("//*[@property='articleBody']//p | //*[@itemprop='articleBody']//p | //div[contains(@class, 'news-content')]//p | //article//p")
            if not paragraphs:
                paragraphs = tree.xpath("//p")

            # Çekilen paragraflar temizlenir ve 20 karakterden uzun olan anlamlı metinler listeye eklenir
            valid_paragraphs = [
                p.text_content().strip() if hasattr(p, "text_content") else str(p).strip() 
                for p in paragraphs 
                if len(p.text_content().strip() if hasattr(p, "text_content") else str(p).strip()) > 20
            ]
            content = "\n\n".join(valid_paragraphs)

            # Elde edilen tüm veriler düzenli bir sözlük (dictionary) formatında döndürülür
            return {
                "title": title.strip(),
                "spot": spot.strip(),
                "content": content.strip(),
                "news_date": news_date.strip(),
                "image_url": image_url.strip(),
                "news_url": news_url
            }

        except Exception:
            return None

    def _get_xpath_text(self, tree, xpath_query):
        """
        Verilen XPath veya meta sorgusunu HTML ağacı üzerinde çalıştırır, 
        bulunan ilk sonucun metinsel değerini güvenli bir şekilde ayıklayıp döndürür.
        """
        if not xpath_query:
            return ""
        results = tree.xpath(xpath_query)
        if results:
            first_res = results[0]
            if hasattr(first_res, "text_content"):
                return first_res.text_content().strip()
            return str(first_res).strip()
        return ""

    def save_to_json(self, data, filename):
        """
        Toplanan başarılı veya hatalı verileri Türkçe karakter bozulmalarını 
        önleyerek (ensure_ascii=False) ve okunabilir formatta (indent=4) 
        belirtilen JSON dosyasına kaydeder.
        """
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"[HATA] {filename} kaydedilemedi: {e}")