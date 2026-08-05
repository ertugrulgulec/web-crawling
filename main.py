import sys
from core.web_crawler import WebCrawler
from core.list_news_interactive import ListNewsInteractive
from db.database import close_connection_pool


def main():
    argument_list = sys.argv[1:]

    if not argument_list:
        print("Lütfen bir komut girin. Örnek: python main.py listnews VEYA python main.py webcrawler")
        return

    command = argument_list[0].lower()

    try:
        if command == "listnews":
            news_lister = ListNewsInteractive()
            news_lister.list_news_interactive()

        elif command == "webcrawler":
            crawler = WebCrawler()
            crawler.start_crawling()

        else:
            print(
                f"Bilinmeyen komut: '{command}'. Kullanabileceğiniz komutlar: 'webcrawler' veya 'listnews'"
            )
    finally:
        close_connection_pool()


if __name__ == "__main__":
    main()
