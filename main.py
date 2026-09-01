import sys
from core.web_crawler import WebCrawler
from core.list_news_interactive import ListNewsInteractive
from db.repository import delete_old_news
from db.database import close_connection_pool


def main():
    argument_list = sys.argv[1:]

    if not argument_list:
        print("Lütfen bir komut girin. Örnek: python main.py webcrawler | python main.py cleanup | python main.py listnews")
        return

    command = argument_list[0].lower()

    try:
        if command == "listnews":
            news_lister = ListNewsInteractive()
            news_lister.list_news_interactive()

        elif command == "webcrawler":
            crawler = WebCrawler()
            crawler.start_crawling()

        elif command == "cleanup":
            days = 2
            if len(argument_list) > 1 and argument_list[1].isdigit():
                days = int(argument_list[1])
            print(f"[TEMİZLİK] {days} günden eski haberler siliniyor...")
            delete_old_news(days=days)

        else:
            print(
                f"Bilinmeyen komut: '{command}'. Kullanabileceğiniz komutlar: 'webcrawler', 'cleanup', 'listnews'"
            )
    finally:
        close_connection_pool()


if __name__ == "__main__":
    main()
