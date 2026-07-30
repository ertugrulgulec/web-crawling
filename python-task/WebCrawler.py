import json
import requests
from urllib.parse import urljoin
from lxml import html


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
        """Tüm siteleri tek merkezden XPath ile tarayan ana servis metodu."""
        try:
            url = site_config["url"]
            site_name = site_config["name"]
            xpaths = site_config["xpaths"]
        except KeyError as e:
            print(f"[{site_config.get('name', 'Bilinmeyen')}] Eksik XPath konfigürasyon alanı: {e}")
            return []

        print(f"\n[{site_name}] Ana sayfa taranıyor: {url}")
        news_list = []

        try:
            response = self.session.get(url, timeout=self.request_timeout)
        except requests.RequestException as e:
            print(f"[{site_name}] Bağlantı hatası: {e}")
            return []

        if response.status_code != 200:
            print(f"[{site_name}] Bağlantı başarısız! HTTP Kodu: {response.status_code}")
            return []

        # HTML'i lxml ağacına dönüştür
        tree = html.fromstring(response.content)
        card_xpath = xpaths.get("card", "")
        articles = tree.xpath(card_xpath)

        if not articles:
            print(f"[{site_name}] UYARI: '{card_xpath}' XPath'i ile hiçbir kart bulunamadı.")
            return []

        print(f"[{site_name}] Toplam {len(articles)} adet kart bulundu. Detaylar işleniyor...")

        for article in articles:
            title = self._extract_by_xpath(article, xpaths.get("title"))
            spot = self._extract_by_xpath(article, xpaths.get("spot"))
            news_url = self._extract_link_by_xpath(article, xpaths.get("news_url"), base_url=url)
            image_url = self._extract_link_by_xpath(article, xpaths.get("image_url"), base_url=url)

            # Detay sayfasındaki metni çek (veya yoksa spot'u kullan)
            content_xpath = xpaths.get("content_body")
            content = self._fetch_full_content(news_url, content_xpath, title) if news_url else ""
            if not content:
                content = spot

            if title or news_url:
                news_list.append({
                    "title": title,
                    "spot": spot,
                    "content": content,
                    "news_url": news_url,
                    "image_url": image_url,
                })

        print(f"[{site_name}] Toplam {len(news_list)} haber çekildi.")
        return news_list

    def _extract_by_xpath(self, element, xpath_query):
        """Kart içindeki metni XPath ile çeker."""
        if not xpath_query:
            return ""
        results = element.xpath(xpath_query)
        if results:
            # lxml string dönmüşse doğrudan temizle, eleman döndüyse text_content al
            if isinstance(results[0], str):
                return results[0].strip()
            return results[0].text_content().strip()
        return ""

    def _extract_link_by_xpath(self, element, xpath_query, base_url):
        """Href veya Src URL değerlerini XPath ile çeker ve tam URL yapar."""
        if not xpath_query:
            return ""
        results = element.xpath(xpath_query)
        if results:
            raw_url = str(results[0]).strip()
            return urljoin(base_url, raw_url)
        return ""

    def _fetch_full_content(self, news_url, content_xpath, title=""):
        """Detay sayfasına giderek ilgili XPath'teki paragraf metinlerini toplar."""
        if not news_url or not content_xpath:
            return ""
            
        try:
            res = self.session.get(news_url, timeout=self.detail_timeout)
        except requests.RequestException:
            return ""

        if res.status_code != 200:
            return ""

        detail_tree = html.fromstring(res.content)
        
        # Çöp etiketleri temizle (script, style vb.)
        for trash in detail_tree.xpath("//script | //style | //iframe | //header | //footer | //nav"):
            trash.getparent().remove(trash)

        paragraphs = detail_tree.xpath(content_xpath)
        valid_paragraphs = [
            p.text_content().strip()
            for p in paragraphs
            if len(p.text_content().strip()) > 20 and not p.text_content().strip().startswith("Yazar:")
        ]
        return "\n\n".join(valid_paragraphs)

    def save_to_json(self, data, filename="haberler.json"):
        """Tüm çekilen verileri JSON olarak kaydeder."""
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            print(f"\n[save_to_json] Veriler başarıyla '{filename}' dosyasına kaydedildi.")
        except Exception as e:
            print(f"[save_to_json] Hata oluştu: {e}")