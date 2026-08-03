import sys
from core.web_crawler import WebCrawler
from core.list_news_interactive import ListNewsInteractive
from core.config import sites_to_crawl


def main():
    argument_list = sys.argv[1:]

    if not argument_list:
        print("Lütfen bir komut girin. Örnek: python main.py listnews VEYA python main.py webcrawler")
        return

    command = argument_list[0].lower()

    if command == "listnews":
        news_lister = ListNewsInteractive()
        news_lister.list_news_interactive("data/news.json")

    elif command == "webcrawler":
        crawler = WebCrawler()
        all_news = {}
        all_errors = {}

        for site in sites_to_crawl:
            success_list, error_list = crawler.openwl_site(site)
            site_name = site["name"]

            if success_list:
                all_news[site_name] = success_list
            if error_list:
                all_errors[site_name] = error_list

        # Toplanan haber ve hataları JSON dosyalarına kaydet
        crawler.save_to_json(all_news, "data/news.json")
        crawler.save_to_json(all_errors, "data/errors.json")
        print(
            "\n[BİLGİ] Tarama tamamlandı. Veriler 'data/' dizinine başarıyla kaydedildi.")

    else:
        print(
            f"Bilinmeyen komut: '{command}'. Kullanabileceğiniz komutlar: 'webcrawler' veya 'listnews'"
        )


if __name__ == "__main__":
    main()
