import requests
from urllib.parse import urljoin, urlparse
from lxml import html
from datetime import datetime

from core.config import (
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_DETAIL_TIMEOUT,
)
from core.rabbitmq_publisher import RabbitMQPublisher
from db.repository import save_news_to_db, get_active_sites_from_db, save_errors_to_db, delete_old_news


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
        self.rabbitmq_publisher = RabbitMQPublisher()

    def start_crawling(self):
        """Tüm siteleri veritabanından çeker, tarar ve sonuçları RabbitMQ 'news_queue' kuyruğuna ve PostgreSQL'e kaydeder."""

        # Tarama öncesinde 2 günden eski haberleri otomatik temizliyoruz
        print("\n[BİLGİ] Veritabanı temizliği başlatılıyor (2 günden eski haberler siliniyor)...")
        delete_old_news(days=2)

        sites_to_crawl = get_active_sites_from_db()

        if not sites_to_crawl:
            print("\n[BİLGİ] Veritabanında taranacak aktif site bulunamadı.")
            return

        # RabbitMQ Bağlantısını Başlatıyoruz
        self.rabbitmq_publisher.connect()

        try:
            for site in sites_to_crawl:
                domain_id = site["domain_id"]
                url_id = site["url_id"]
                site_name = site["name"]

                success_list, error_list = self.openwl_site(site)

                # Başarılı haberleri RabbitMQ kuyruğuna ve veritabanına aktar
                if success_list:
                    # RabbitMQ Kuyruğuna Gönderim
                    formatted_news_items = []
                    for item in success_list:
                        item_copy = dict(item)
                        item_copy["domain_id"] = domain_id
                        item_copy["url_id"] = url_id
                        item_copy["site_name"] = site_name
                        formatted_news_items.append(item_copy)
                    
                    self.rabbitmq_publisher.publish_batch(formatted_news_items)

                    # Veritabanına Yedekleme/Kayıt
                    try:
                        save_news_to_db(success_list, domain_id, url_id, site_name)
                    except Exception as db_err:
                        print(f"[BİLGİ] Veritabanı doğrudan kaydı uyarısı (kuyruk tüketici işleyecek): {db_err}")

                # Hata veren linkleri kaydet
                if error_list:
                    try:
                        save_errors_to_db(error_list, domain_id, url_id)
                    except Exception as err_log_ex:
                        print(f"[HATA LOG] Hata günlüğü kaydedilirken uyarı: {err_log_ex}")
        finally:
            self.rabbitmq_publisher.close()

        print("\n[BİLGİ] Tarama ve RabbitMQ kuyruğuna aktarım işlemi tamamlandı.")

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

    # Evrensel (Universal Meta/HTML) Fallback XPath Kuralları (B Planı) - Sırayla Denenir
    FALLBACK_XPATHS = {
        "title": [
            "//meta[@property='og:title']/@content",
            "//meta[@name='twitter:title']/@content",
            "//h1/text()",
            "//title/text()"
        ],
        "spot": [
            "//meta[@property='og:description']/@content",
            "//meta[@name='description']/@content",
            "//meta[@name='twitter:description']/@content"
        ],
        "image_url": [
            "//meta[@property='og:image']/@content",
            "//meta[@name='twitter:image']/@content",
            "//article//img/@src",
            "//img/@src"
        ],
        "news_date": [
            "//meta[@property='article:published_time']/@content",
            "//meta[@name='pubdate']/@content",
            "//meta[@name='date']/@content",
            "//time/@datetime",
            "//time/text()"
        ],
        "content_body": [
            "//article//p",
            "//p"
        ]
    }

    def _get_xpath_rule(self, xpaths_dict, key, default_xpath):
        """Veritabanından gelen kural None/boş ise varsayılan XPath'i döner."""
        val = xpaths_dict.get(key) if isinstance(xpaths_dict, dict) else None
        if val and str(val).strip():
            return str(val).strip()
        return default_xpath

    def _get_xpath_text(self, tree, xpath_query):
        """
        Verilen XPath sorgusunu güvenli bir şekilde çalıştırır.
        Hatalı XPath sözdiziminde veya boş sonuçta boş dize döner.
        """
        if not xpath_query or not str(xpath_query).strip():
            return ""
        try:
            results = tree.xpath(xpath_query)
            if results:
                first_res = results[0]
                if hasattr(first_res, "text_content"):
                    return first_res.text_content().strip()
                return str(first_res).strip()
        except Exception:
            # Hatalı/patlayan DB XPath kuralı durumunda güvenle boş dize döner
            pass
        return ""

    def _extract_field_with_fallback(self, tree, xpaths, field_name):
        """
        Aşamalı (Multi-Tier) Veri Çıkarma:
        1. Aşama: Veritabanında tanımlı kuralı dene (varsa).
        2. Aşama: Veritabanı kuralı boş dönerse veya patlarsa evrensel meta etiketlere/varsayılana düş (B Planı).
        """
        db_rule = xpaths.get(field_name) if isinstance(xpaths, dict) else None

        # 1. Aşama: Veritabanı Kuralı
        if db_rule and str(db_rule).strip():
            value = self._get_xpath_text(tree, db_rule)
            if value:
                return value

        # 2. Aşama: B Planı (Sırasıyla Candidate Fallback Rules)
        fallback_rules = self.FALLBACK_XPATHS.get(field_name, [])
        if isinstance(fallback_rules, str):
            fallback_rules = [fallback_rules]

        for rule in fallback_rules:
            value = self._get_xpath_text(tree, rule)
            if value:
                return value

        return ""

    def _extract_content_with_fallback(self, tree, xpaths):
        """
        İçerik (paragraflar) için aşamalı veri çıkarma:
        1. Aşama: DB kuralı varsa dene ve paragrafları birleştir.
        2. Aşama: Sonuç boşsa varsayılan //article//p veya //p ile paragrafları çek.
        """
        db_rule = xpaths.get("content_body") if isinstance(xpaths, dict) else None

        def _get_paragraphs(xpath_expr):
            if not xpath_expr:
                return []
            try:
                paragraphs = tree.xpath(xpath_expr)
                valid = []
                for p in paragraphs:
                    text = p.text_content().strip() if hasattr(p, "text_content") else str(p).strip()
                    if len(text) > 20:
                        valid.append(text)
                return valid
            except Exception:
                return []

        # 1. Aşama: Veritabanı Kuralı
        if db_rule and str(db_rule).strip():
            valid_paragraphs = _get_paragraphs(db_rule)
            if valid_paragraphs:
                return "\n\n".join(valid_paragraphs)

        # 2. Aşama: B Planı (Sırasıyla Fallback //article//p veya //p)
        fallback_rules = self.FALLBACK_XPATHS.get("content_body", ["//p"])
        if isinstance(fallback_rules, str):
            fallback_rules = [fallback_rules]

        for rule in fallback_rules:
            fallback_paragraphs = _get_paragraphs(rule)
            if fallback_paragraphs:
                return "\n\n".join(fallback_paragraphs)

        return ""


    def _extract_from_detail(self, news_url, xpaths):
        try:
            res = self.session.get(news_url, timeout=self.detail_timeout)
            if res.status_code != 200:
                return None

            tree = html.fromstring(res.content)

            # Aşamalı (Multi-Tier Fallback) Çıkarma
            title = self._extract_field_with_fallback(tree, xpaths, "title")
            spot = self._extract_field_with_fallback(tree, xpaths, "spot")
            image_url = self._extract_field_with_fallback(tree, xpaths, "image_url")
            raw_date = self._extract_field_with_fallback(tree, xpaths, "news_date")
            news_date = self._normalize_date(raw_date)

            content = self._extract_content_with_fallback(tree, xpaths)

            return {
                "title": title.strip(),
                "spot": spot.strip(),
                "content": content.strip(),
                "news_date": news_date.strip(),
                "image_url": image_url.strip(),
                "news_url": news_url,
                "url": news_url
            }

        except Exception as e:
            print(f"[İSTİSNA YAKALANDI] Detay çekilemedi ({news_url}): {e}")
            return None

