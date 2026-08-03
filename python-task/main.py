import sys
import json
from web_crawler import WebCrawler

def list_news_interactive(json_filename="news.json"):
    """Kullanıcıdan domain isteyip kaydedilen JSON verisinden o siteye ait haberleri listeler."""
    try:
        with open(json_filename, "r", encoding="utf-8") as f:
            all_news = json.load(f)
    except FileNotFoundError:
        print(f"\n[HATA] '{json_filename}' dosyası bulunamadı! Önce 'python main.py webcrawler' komutu ile haber taraması yapmalısın.")
        return
    except Exception as e:
        print(f"\n[HATA] Dosya okunamadı: {e}")
        return

    if not all_news:
        print("\n[BİLGİ] Kayıtlı hiç haber bulunmuyor.")
        return

    # Kullanıcıdan hangi domaini istediğini soralım
    print("\n--- HABER LİSTELEME MODU ---")
    target_domain = input("Hangi domainden haber istiyorsun? (Örn: trthaber, hurriyet): ").strip().lower()

    if not target_domain:
        print("[UYARI] Domain boş bırakılamaz.")
        return

    matched_news = []
    
    # JSON yapısı sözlük (grouped_success) formatında kaydedildiği için buraları tarıyoruz
    if isinstance(all_news, dict):
        for site_name, news_list in all_news.items():
            # Eğer sitenin adı veya haberin URL'si girilen domaini içeriyorsa al
            if target_domain in site_name.lower():
                matched_news.extend(news_list)
            else:
                for news in news_list:
                    if target_domain in news.get("news_url", "").lower():
                        matched_news.append(news)
    elif isinstance(all_news, list):
        for news in all_news:
            if target_domain in news.get("news_url", "").lower():
                matched_news.append(news)

    # Sonuçları ekrana bastıralım
    if matched_news:
        print(f"\n[{target_domain}] aramasına ait {len(matched_news)} haber bulundu:\n" + "="*50)
        for idx, news in enumerate(matched_news, 1):
            print(f"{idx}. Başlık : {news.get('title')}")
            print(f"   Özet   : {news.get('spot')}")
            print(f"   Tarih  : {news.get('news_date')}")
            print(f"   Link   : {news.get('news_url')}")
            print("-" * 50)
    else:
        print(f"\n[{target_domain}] aramasına ait kayıtlı bir haber bulunamadı. (news.json içinde bu isim geçmiyor olabilir)")


def main():
    argument_list = sys.argv[1:]

    if not argument_list:
        print("Lütfen bir komut girin. Örnek: python main.py list-news VEYA python main.py webcrawler")
        return

    command = argument_list[0].lower()

    if command == "list-news":
        list_news_interactive("news.json")

    elif command == "webcrawler":
        crawler = WebCrawler()

        sites_to_crawl = [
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
            {
                "name": "sozcu.com.tr",
                "url": "https://www.sozcu.com.tr/son-dakika/"
            },
            {
                "name": "haberturk.com",
                "url": "https://www.haberturk.com/"
            },
            {
                "name": "ntv.com.tr",
                "url": "https://www.ntv.com.tr/son-dakika/"
            },
            {
                "name": "cnnturk.com",
                "url": "https://www.cnnturk.com/son-dakika/"
            },
            {
                "name": "ensonhaber.com",
                "url": "https://www.ensonhaber.com/"
            }
        ]

        grouped_success = {}
        grouped_errors = {}

        for site in sites_to_crawl:
            success_data, error_data = crawler.crawl_site(site)

            if success_data:
                grouped_success[site["name"]] = success_data

            if error_data:
                grouped_errors[site["name"]] = error_data

        if grouped_success:
            crawler.save_to_json(grouped_success, "news.json")
            print("\n[BAŞARILI] Eksiksiz veriler 'news.json' dosyasına yazıldı.")

        if grouped_errors:
            crawler.save_to_json(grouped_errors, "errors.json")
            print("[BİLGİ] Çekilemeyen veya eksik verisi olan linkler 'errors.json' dosyasına loglandı.")
    else:
        print(f"Bilinmeyen komut: '{command}'. Kullanabileceğiniz komutlar: 'webcrawler' veya 'list-news'")


if __name__ == "__main__":
    main()