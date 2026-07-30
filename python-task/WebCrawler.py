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
        url = site_config["url"]
        site_name = site_config["name"]
        xpaths = site_config["xpaths"]
        news_list = []

        print(f"\n[{site_name}] ADIM 1: Siteye Giriliyor -> {url}")
        try:
            response = self.session.get(url, timeout=self.request_timeout)
            if response.status_code != 200:
                print(f"[{site_name}] Bağlantı reddedildi! HTTP: {response.status_code}")
                return []
        except requests.RequestException as e:
            print(f"[{site_name}] Bağlantı hatası: {e}")
            return []

        # ADIM 2: Linkleri Tespit Et
        tree = html.fromstring(response.content)
        raw_links = tree.xpath(xpaths.get("news_url_list", "//a/@href"))
        
        valid_links = set()
        for href in raw_links:
            full_url = urljoin(url, str(href).strip())
            # Yalnızca haber linklerini süz, sosyal medya vs. engelle
            if any(k in full_url for k in ["-haberi/", "/haber/", ".html", "/gundem/", "/detay/"]) and not any(ign in full_url for ign in ["facebook", "twitter", "instagram", "youtube", "whatsapp"]):
                valid_links.add(full_url)

        print(f"[{site_name}] ADIM 2: {len(valid_links)} Adet Haber Linki Tespit Edildi.")

        # ADIM 3: Tek Tek O Haber Detay Linklerine Gir
        for idx, news_url in enumerate(list(valid_links)[:20], 1): # İlk 20 haberi gezer (test için)
            print(f"  -> [{idx}] Detaya Giriliyor: {news_url}")
            
            # ADIM 4: Tanımlı XPath'lere Göre İçerikleri Çıkar
            article_data = self._extract_from_detail(news_url, xpaths)
            
            if article_data and article_data.get("title"):
                # ADIM 5: Listeye Ekle
                news_list.append(article_data)

        print(f"[{site_name}] İŞLEM TAMAM: {len(news_list)} haber bu domainin listesine eklendi.")
        return news_list

    def _extract_from_detail(self, news_url, xpaths):
        """Doğrudan haberin asıl sayfasına girip veriyi söker"""
        try:
            res = self.session.get(news_url, timeout=self.detail_timeout)
            if res.status_code != 200:
                return None

            tree = html.fromstring(res.content)

            # Çöp elementleri sayfadan temizle
            for trash in tree.xpath("//script | //style | //iframe | //header | //footer | //nav"):
                parent = trash.getparent()
                if parent is not None:
                    parent.remove(trash)

            title = self._get_xpath_text(tree, xpaths.get("title"))
            spot = self._get_xpath_text(tree, xpaths.get("spot"))
            image_url = self._get_xpath_text(tree, xpaths.get("image_url"))

            # Detaydaki metin paragraflarını topla
            paragraphs = tree.xpath(xpaths.get("content_body", "//article//p"))
            valid_paragraphs = []
            for p in paragraphs:
                text = p.text_content().strip() if hasattr(p, "text_content") else str(p).strip()
                if len(text) > 20:
                    valid_paragraphs.append(text)
            
            content = "\n\n".join(valid_paragraphs)

            # İçerik yoksa veya sadece başlık varsa boş döndürmesin diye ufak bir önlem
            if not title:
                return None

            return {
                "title": title,
                "spot": spot if spot else (content[:150] + "..." if content else ""),
                "content": content,
                "news_url": news_url,
                "image_url": image_url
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

    def save_to_json(self, data, filename="haberler.json"):
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            print(f"\n[BAŞARILI] Veriler '{filename}' dosyasına domain bazlı yazıldı.")
        except Exception as e:
            print(f"[HATA] {e}")