import sys
from web_crawler import WebCrawler


def main():
    argument_list = sys.argv[1:]

    if len(argument_list) > 0 and argument_list[0].lower() == "webcrawler":
        crawler = WebCrawler()

        sites_to_crawl = [
            # --- XPATH TANIMLI ESKİ 5 SİTE ---
            {
                "name": "haberler.com",
                "url": "https://www.haberler.com/",
                "xpaths": {
                    "news_url_list": "//div[contains(@class, 'hbBox')]//a/@href | //main//a/@href",
                    "title": "//h1//text()",
                    "spot": "//h2[contains(@class, 'spot')]//text()",
                    "image_url": "//article//img/@src",
                    "content_body": "//*[@id='mainContent']//p",
                    "news_date": "//time/@datetime"
                }
            },
            {
                "name": "sondakika.com",
                "url": "https://www.sondakika.com/",
                "xpaths": {
                    "news_url_list": "//ul[contains(@class, 'news-list')]//a/@href | //div[contains(@class, 'news')]//a/@href | //a/@href",
                    "title": "//h1//text()",
                    "spot": "//h2//text()",
                    "image_url": "//img/@src",
                    "content_body": "//article//p",
                    "news_date": "//div[contains(@class, 'date')]//text()"
                }
            },
            {
                "name": "milliyet.com.tr",
                "url": "https://www.milliyet.com.tr/gundem/",
                "xpaths": {
                    "news_url_list": "//a[contains(@class, 'category-slider__link')]/@href | //div[contains(@class, 'category-card')]//a/@href",
                    "title": "//h1//text()",
                    "spot": "//h2//text()",
                    "image_url": "//img[contains(@class, 'nd-article__image')]/@src | //div[contains(@class, 'news-detail-image')]//img/@src",
                    "content_body": "//*[@property='articleBody']//p",
                    "news_date": "//time/@datetime | //span[contains(@class, 'nd-article__info-date')]//text()"
                }
            },
            {
                "name": "hurriyet.com.tr",
                "url": "https://www.hurriyet.com.tr/gundem/",
                "xpaths": {
                    "news_url_list": "//div[contains(@class, 'news-card')]//a/@href | //a/@href",
                    "title": "//h1//text()",
                    "spot": "//h2//text()",
                    "image_url": "//img/@src",
                    "content_body": "//*[@property='articleBody']//p",
                    "news_date": "//span[contains(@class, 'news-date')]//text()"
                }
            },
            {
                "name": "trthaber.com",
                "url": "https://www.trthaber.com/son-dakika-haberleri/",
                "xpaths": {
                   "news_url_list": "//div[contains(@class, 'standard-card')]//div[contains(@class, 'title')]//a/@href",
                    "title": "//h1//text()",
                    "spot": "//h2//text()",
                    "image_url": "//img/@src",
                   "content_body": "//div[contains(@class, 'news-content')]//p",
                    "news_date": "//div[contains(@class, 'date')]//text()"
                }
            },
            # --- XPATH TANIMSIZ (META ETİKETİYLE ÇALIŞACAK) 5 YENİ SİTE ---
            {
                "name": "sozcu.com.tr",
                "url": "https://www.sozcu.com.tr/son-dakika"
                # xpaths bilerek boş bırakıldı, sistem meta tag'lere düşecek
            },
            {
                "name": "haberturk.com",
                "url": "https://www.haberturk.com/son-dakika"
            },
            {
                "name": "ntv.com.tr",
                "url": "https://www.ntv.com.tr/son-dakika"
            },
            {
                "name": "cnnturk.com",
                "url": "https://www.cnnturk.com/son-dakika"
            },
            {
                "name": "ensonhaber.com",
                "url": "https://www.ensonhaber.com/son-dakika"
            }
        ]

        # Domain bazlı sonuçların tutulacağı sözlükler
        grouped_success = {}
        grouped_errors = {}

        for site in sites_to_crawl:
            success_data, error_data = crawler.crawl_site(site)

            if success_data:
                grouped_success[site["name"]] = success_data

            if error_data:
                grouped_errors[site["name"]] = error_data

        # Başarılı haberleri JSON'a yaz
        if grouped_success:
            crawler.save_to_json(grouped_success, "haberler.json")
            print("\n[BAŞARILI] Eksiksiz veriler 'haberler.json' dosyasına yazıldı.")

        # Hatalı/Eksik haberleri JSON'a yaz
        if grouped_errors:
            crawler.save_to_json(grouped_errors, "errors.json")
            print("[BİLGİ] Çekilemeyen veya eksik verisi olan linkler 'errors.json' dosyasına loglandı.")

    else:
        print("Lütfen terminalde 'py main.py webcrawler' komutunu çalıştırın.")


if __name__ == "__main__":
    main()