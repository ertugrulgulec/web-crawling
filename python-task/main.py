import sys
from WebCrawler import WebCrawler

def main():
    argumentList = sys.argv[1:]

    if len(argumentList) > 0 and argumentList[0].lower() == "webcrawler":
        crawler = WebCrawler()

        sites_to_crawl = [
            {
                "name": "gencayyildiz.com",
                "url": "https://www.gencayyildiz.com/blog/",
                "selectors": {
                    "card": "article.post",
                    "title": "h2.entry-title, h2",
                    "spot": "div.excerpt, .excerpt",
                    "news_url": "h2 a",
                    "image_url": "img",
                    "content_body": "div.entry, div.post-inner, article.type-post"
                }
            },
            {
                "name": "ShiftDelete.Net",
                "url": "https://shiftdelete.net/",
                "selectors": {
                    "card": "a.sdn-recent-post-item",
                    "title": "h3",
                    "spot": "h3",
                    "news_url": "a",
                    "image_url": "img",
                    "content_body": "article"
                }
            }
        ]

        all_news = []

        for site in sites_to_crawl:
            print(f"\n--- {site['name']} Taranıyor ---")
            site_news = crawler.crawl_site(site)
            if site_news:
                all_news.extend(site_news)

        if all_news:
            crawler.save_to_json(all_news, "haberler.json")
            print(f"\nTüm sitelerden toplam {len(all_news)} haber 'haberler.json' dosyasına yazıldı.")
        else:
            print("\nHabere ulaşılamadı veya veri çekilemedi.")

    else:
        print("Lütfen 'py main.py webcrawler' komutunu kullanın.")

if __name__ == "__main__":
    main()