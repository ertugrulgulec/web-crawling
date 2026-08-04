import json
import os
import requests
from urllib.parse import urljoin, urlparse
from lxml import html
from datetime import datetime

from core.config import (
    ERRORS_JSON_PATH,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_DETAIL_TIMEOUT,
)
from db.repository import save_news_to_db, get_active_sites_from_db


class WebCrawler:
    """
    Web sitelerini taramak, sayfalardaki haber linklerini toplamak ve
    ilgili haberlerin detaylarını (başlık, özet, içerik, tarih, görsel)
    meta etiketleri veya evrensel seçiciler aracılığıyla çekmek için
    tasarlanmış ana sınıftır.
    """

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

    def __init__(self, request_timeout=DEFAULT_REQUEST_TIMEOUT, detail_timeout=DEFAULT_DETAIL_TIMEOUT):
        self.request_timeout = request_timeout
        self.detail_timeout = detail_timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def start_crawling(self):
        """Tüm siteleri veritabanından çeker, tarar ve sonuçları PostgreSQL'e kaydeder."""

        sites_to_crawl = get_active_sites_from_db()

        if not sites_to_crawl:
            print("\n[BİLGİ] Veritabanında taranacak aktif site bulunamadı.")
            return

        all_errors = {}

        for site in sites_to_crawl:
            domain_id = site["domain_id"]
            url_id = site["url_id"]
            site_name = site["name"]

            success_list, error_list = self.openwl_site(site)

            if success_list:
                save_news_to_db(success_list, domain_id, url_id, site_name)

            if error_list:
                all_errors[site_name] = error_list

        if all_errors:
            self.save_to_json(all_errors, ERRORS_JSON_PATH)

        print("\n[BİLGİ] Tarama ve veritabanına kaydetme işlemi tamamlandı.")

    def openwl_site(self, site_config):
        url = site_config["url"]
        site_name = site_config["name"]
        xpaths = site_config.get("xpaths", {}) or {}

        print(f"\n[{site_name}] Sayfaya Giriliyor -> {url}")
        try:
            response = self.session.get(url, timeout=self.request_timeout)
            if response.status_code != 200:
                print(
                    f"[{site_name}] Bağlantı reddedildi! HTTP: {response.status_code}")
                return [], []
        except requests.RequestException as e:
            print(f"[{site_name}] Bağlantı hatası: {e}")
            return [], []

        tree = html.fromstring(response.content)

        link_xpath = self._get_xpath_rule(xpaths, "news_url_list", "//a/@href")
        raw_links = tree.xpath(link_xpath)

        parsed_site = urlparse(url)
        site_host = parsed_site.netloc.lower().replace("www.", "")

        valid_links = set()
        ignorable = [
            "facebook", "twitter", "instagram", "youtube", "linkedin",
            "whatsapp", "javascript:", "mailto:", ".jpg", ".png", ".css", ".js"
        ]

        for href in raw_links:
            full_url = urljoin(url, str(href).strip())

            if any(ign in full_url.lower() for ign in ignorable):
                continue

            if full_url.rstrip("/") == url.rstrip("/"):
                continue

            parsed_link = urlparse(full_url)
            link_host = parsed_link.netloc.lower().replace("www.", "")

            # Ana domain eşleşmesi (www. olan/olmayan veya sub-domain'ler için güvenli kontrol)
            if site_host and link_host and (site_host in link_host or link_host in site_host):
                valid_links.add(full_url)

        print(
            f"[{site_name}] Toplam {len(valid_links)} link bulundu. Detaylar taranıyor...")

        success_list = []
        error_list = []

        news_urls = list(valid_links)
        for news_url in news_urls:
            article_data = self._extract_from_detail(news_url, xpaths)

            if article_data:
                if not article_data.get("title") or not article_data.get("spot") or not article_data.get("content"):
                    print(f"[EKSİK VERİ] Link: {news_url}")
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

        print(
            f"[{site_name}] {len(success_list)} Başarılı, {len(error_list)} Hatalı.")
        return success_list, error_list

    def save_to_json(self, data, filename):
        """Hataları veya ek verileri JSON dosyasına kaydeder."""
        existing_data = {}

        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    content = f.read()
                    if content.strip():
                        existing_data = json.loads(content)
            except Exception:
                existing_data = {}

        if isinstance(data, dict):
            existing_data.update(data)
        else:
            existing_data = data

        try:
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(existing_data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"[HATA] {filename} kaydedilemedi: {e}")

    def _normalize_date(self, raw_date_str):
        if not raw_date_str:
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S.000")

        cleaned = str(raw_date_str).strip()

        if "+" in cleaned:
            cleaned = cleaned.split("+")[0].strip()
        if cleaned.endswith("Z"):
            cleaned = cleaned.rstrip("Z").strip()

        cleaned = cleaned.replace("T", " ")

        # 1. ISO Standardı (%Y-%m-%d HH:MM:SS)
        try:
            parsed_dt = datetime.strptime(cleaned[:19], "%Y-%m-%d %H:%M:%S")
            return parsed_dt.strftime("%Y-%m-%d %H:%M:%S.000")
        except ValueError:
            pass

        # 2. Türkçe / Avrupa Tarih Formatı (DD.MM.YYYY veya DD/MM/YYYY)
        for fmt in ("%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
            try:
                parsed_dt = datetime.strptime(cleaned[:19], fmt)
                return parsed_dt.strftime("%Y-%m-%d %H:%M:%S.000")
            except ValueError:
                pass

        # 3. YYYY-MM-DD sadece tarih formatı
        if len(cleaned) >= 10:
            date_part = cleaned[:10].replace(".", "-").replace("/", "-")
            parts = date_part.split("-")
            if len(parts) == 3 and len(parts[0]) == 4:  # YYYY-MM-DD
                return f"{date_part} 00:00:00.000"

        return datetime.now().strftime("%Y-%m-%d %H:%M:%S.000")

    def _get_xpath_rule(self, xpaths_dict, key, default_xpath):
        """Veritabanından gelen kural None/boş ise varsayılan XPath'i döner."""
        val = xpaths_dict.get(key) if isinstance(xpaths_dict, dict) else None
        if val and str(val).strip():
            return str(val).strip()
        return default_xpath

    def _extract_from_detail(self, news_url, xpaths):
        try:
            res = self.session.get(news_url, timeout=self.detail_timeout)
            if res.status_code != 200:
                return None

            tree = html.fromstring(res.content)

            # DB'den kural gelmişse onu al, NULL/boş gelmişse varsayılan XPath seçiciye düş
            title_xpath = self._get_xpath_rule(
                xpaths, "title", "//meta[@property='og:title']/@content | //title/text()")
            spot_xpath = self._get_xpath_rule(
                xpaths, "spot", "//meta[@property='og:description']/@content | //meta[@name='description']/@content")
            image_xpath = self._get_xpath_rule(
                xpaths, "image_url", "//meta[@property='og:image']/@content")
            date_xpath = self._get_xpath_rule(
                xpaths, "news_date", "//meta[@property='article:published_time']/@content")
            content_xpath = self._get_xpath_rule(
                xpaths, "content_body", "//p")

            title = self._get_xpath_text(tree, title_xpath)
            spot = self._get_xpath_text(tree, spot_xpath)
            image_url = self._get_xpath_text(tree, image_xpath)
            raw_date = self._get_xpath_text(tree, date_xpath)
            news_date = self._normalize_date(raw_date)

            paragraphs = tree.xpath(content_xpath)
            if not paragraphs:
                paragraphs = tree.xpath("//p")

            valid_paragraphs = [
                p.text_content().strip() if hasattr(p, "text_content") else str(p).strip()
                for p in paragraphs
                if len(p.text_content().strip() if hasattr(p, "text_content") else str(p).strip()) > 20
            ]
            content = "\n\n".join(valid_paragraphs)

            return {
                "title": title.strip(),
                "spot": spot.strip(),
                "content": content.strip(),
                "news_date": news_date.strip(),
                "image_url": image_url.strip(),
                "news_url": news_url,
                "url": news_url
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
