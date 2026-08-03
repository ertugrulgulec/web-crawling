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
        # Sadece siteleri döngüye sokup crawler'a veriyoruz.
        # Kaydetme ve loglama işini crawler sınıfı kendi içinde hallediyor.
        for site in sites_to_crawl:
            crawler.crawl_site(site)

    else:
        print(
            f"Bilinmeyen komut: '{command}'. Kullanabileceğiniz komutlar: 'webcrawler' veya 'listnews'")


if __name__ == "__main__":
    main()
