import json
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


class WebCrawler:
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://www.google.com/"
    
    }

    def __init__(self, request_timeout=10, detail_timeout=8):
        self.request_timeout = request_timeout
        self.detail_timeout = detail_timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def save_to_json(self, data, filename="haberler.json"):
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            print(f"[save_to_json] Veriler başarıyla '{filename}' dosyasına kaydedildi.")
        except Exception as e:
            print(f"[save_to_json] Hata oluştu: {e}")

    def crawl_site(self, site_config):
        try:
            url = site_config["url"]
            site_name = site_config["name"]
            selectors = site_config["selectors"]
        except KeyError as e:
            print(f"[crawl_site] Eksik config alanı: {e}")
            return []

        print(f"[{site_name}] Ana sayfa taranıyor: {url}")
        news_list = []

        try:
            response = self.session.get(url, timeout=self.request_timeout)
        except requests.RequestException as e:
            print(f"[{site_name}] Bağlantı hatası: {e}")
            return []

        if response.status_code != 200:
            print(f"[{site_name}] Bağlantı başarısız: {response.status_code}")
            return []

        soup = BeautifulSoup(response.content, "html.parser")
        articles = soup.select(selectors.get("card", ""))

        for article in articles:
            title = self._extract_text(article, selectors.get("title"))
            spot = self._extract_text(article, selectors.get("spot"))
            news_url = self._extract_link(article, selectors.get("news_url"), base_url=url)
            image_url = self._extract_image(article, selectors.get("image_url"), base_url=url)

            content_selector = selectors.get("content_body")
            content = self._fetch_full_content(news_url, content_selector, title) if news_url else ""
            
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

        print(f"[{site_name}] Toplam {len(news_list)} adet haber çekildi.")
        return news_list

    def _extract_text(self, article, selector):
        if not selector:
            return ""
        elem = article.select_one(selector)
        return elem.text.strip() if elem else ""

    def _extract_link(self, article, selector, base_url):
        if not selector:
            return ""
        if article.name == "a" and article.get("href"):
            return urljoin(base_url, article.get("href"))
        elem = article.select_one(selector)
        href = elem.get("href") if elem else ""
        return urljoin(base_url, href) if href else ""

    def _extract_image(self, article, selector, base_url):
        if not selector:
            return ""
        elem = article.select_one(selector)
        if not elem:
            return ""
        src = (
            elem.get("src") 
            or elem.get("data-src") 
            or elem.get("data-original") 
            or elem.get("data-lazy-src") 
            or ""
        )
        return urljoin(base_url, src) if src else ""

    def _fetch_full_content(self, news_url, content_selector=None, title=""):
        print(f" -> Detay metni çekiliyor: {title[:30]}...")
        try:
            res = self.session.get(news_url, timeout=self.detail_timeout)
        except requests.RequestException as e:
            print(f"    Detay çekilemedi ({news_url}): {e}")
            return ""

        if res.status_code != 200:
            print(f"    Detay sayfası başarısız ({news_url}): {res.status_code}")
            return ""

        detail_soup = BeautifulSoup(res.content, "html.parser")

        for trash in detail_soup.select(
            "script, style, iframe, footer, nav, header, .comments, .post-author, .entry-meta, .ads"
        ):
            trash.decompose()

        article_body = None
        if content_selector:
            for part in content_selector.split(","):
                article_body = detail_soup.select_one(part.strip())
                if article_body:
                    break

        if not article_body:
            article_body = (
                detail_soup.select_one("div.entry-content")
                or detail_soup.select_one("div.entry")
                or detail_soup.select_one("div.post-inner")
                or detail_soup.select_one("article.type-post")
                or detail_soup.select_one("article")
            )

        if not article_body:
            return ""

        paragraphs = article_body.find_all("p")
        valid_paragraphs = [
            p.text.strip()
            for p in paragraphs
            if len(p.text.strip()) > 30 and not p.text.strip().startswith("Yazar:")
        ]
        return "\n\n".join(valid_paragraphs)


if __name__ == "__main__":
    example_config = {
        "name": "Örnek Site",
        "url": "https://example.com",
        "selectors": {
            "card": "article.post",
            "title": "h2.title a",
            "spot": "p.spot",
            "news_url": "h2.title a",
            "image_url": "img.thumb",
            "content_body": "div.entry-content"
        },
    }

    crawler = WebCrawler()
    results = crawler.crawl_site(example_config)
    print(f"\nToplam {len(results)} haber bulundu.")