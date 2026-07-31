import json
import requests
from urllib.parse import urljoin
from lxml import html
from datetime import datetime

class WebCrawler:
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
        self.request_timeout = request_timeout
        self.detail_timeout = detail_timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def crawl_site(self, site_config):
        url = site_config["url"]
        site_name = site_config["name"]
        
        # Eğer listede xpaths tanımlanmamışsa boş bir sözlük olarak al
        xpaths = site_config.get("xpaths", {})

        print(f"\n[{site_name}] Siteye Giriliyor -> {url}")
        try:
            response = self.session.get(url, timeout=self.request_timeout)
            if response.status_code != 200:
                print(f"[{site_name}] Bağlantı reddedildi! HTTP: {response.status_code}")
                return [], []
        except requests.RequestException as e:
            print(f"[{site_name}] Bağlantı hatası: {e}")
            return [], []

        tree = html.fromstring(response.content)
        
        # Link listesi için XPath yoksa genel 'href' etiketlerine bak
        link_xpath = xpaths.get("news_url_list", "//a/@href")
        raw_links = tree.xpath(link_xpath)
        
        valid_links = set()
        for href in raw_links:
            full_url = urljoin(url, str(href).strip())
            # Sadece haber sayfalarını süzgece al
            if any(k in full_url for k in ["-haberi/", "/haber/", ".html", "/gundem/", "/detay/"]) and not any(ign in full_url for ign in ["facebook", "twitter", "instagram", "youtube", "whatsapp"]):
                valid_links.add(full_url)

        print(f"[{site_name}] Toplam {len(valid_links)} link bulundu. Detaylar taranıyor...")

        success_list = []
        error_list = []

        # Testi hızlandırmak için siteden ilk 15 haberi kontrol ediyoruz
        for idx, news_url in enumerate(list(valid_links)[:15], 1):
            article_data = self._extract_from_detail(news_url, xpaths)
            
            if article_data:
                # KRİTİK ŞART: Title, Spot veya Content'ten en az biri yoksa hataya at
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
        """XPath bulamazsa Meta etiketlerini kullanarak veriyi söker."""
        try:
            res = self.session.get(news_url, timeout=self.detail_timeout)
            if res.status_code != 200:
                return None

            tree = html.fromstring(res.content)
            for trash in tree.xpath("//script | //style | //iframe | //header | //footer | //nav"):
                parent = trash.getparent()
                if parent is not None:
                    parent.remove(trash)

            # --- BAŞLIK (TITLE) ---
            title = self._get_xpath_text(tree, xpaths.get("title"))
            if not title: # XPath yoksa veya boşsa META'ya düş
                title = self._get_xpath_text(tree, "//meta[@property='og:title']/@content | //title/text()")

            # --- ÖZET (SPOT) ---
            spot = self._get_xpath_text(tree, xpaths.get("spot"))
            if not spot: # Meta description yedeği
                spot = self._get_xpath_text(tree, "//meta[@property='og:description']/@content | //meta[@name='description']/@content")

            # --- GÖRSEL (IMAGE) ---
            image_url = self._get_xpath_text(tree, xpaths.get("image_url"))
            if not image_url:
                image_url = self._get_xpath_text(tree, "//meta[@property='og:image']/@content")

            # --- TARİH (DATE) ---
            news_date = self._get_xpath_text(tree, xpaths.get("news_date"))
            if not news_date: # Meta tarih yedeği
                news_date = self._get_xpath_text(tree, "//meta[@property='article:published_time']/@content | //meta[@name='pubdate']/@content | //meta[@itemprop='datePublished']/@content")
            if not news_date: # Hiçbir şekilde tarih bulunamazsa güncel zamanı at
                news_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # --- İÇERİK (CONTENT) ---
            content_xpath = xpaths.get("content_body")
            if content_xpath:
                paragraphs = tree.xpath(content_xpath)
            else:
                # Eğer content için xpath tanımlanmamışsa sitelerin en genel haber metni standartlarını kullan
                paragraphs = tree.xpath("//article//p | //main//p | //div[contains(@class, 'content')]//p | //p")
            
            valid_paragraphs = [p.text_content().strip() if hasattr(p, "text_content") else str(p).strip() for p in paragraphs if len(p.text_content().strip() if hasattr(p, "text_content") else str(p).strip()) > 20]
            content = "\n\n".join(valid_paragraphs)

            return {
                "title": title,
                "spot": spot,
                "content": content,
                "news_date": news_date,
                "image_url": image_url,
                "news_url": news_url
            }

        except Exception:
            return None

    def _get_xpath_text(self, tree, xpath_query):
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
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"[HATA] {filename} kaydedilemedi: {e}")