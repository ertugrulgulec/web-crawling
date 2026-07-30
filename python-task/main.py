import sys
from WebCrawler import WebCrawler

def main():
    argumentList = sys.argv[1:]

    if len(argumentList) > 0 and argumentList[0].lower() == "webcrawler":
        crawler = WebCrawler()

        # Her sitenin bağımsız XPath haritası
        sites_to_crawl = [
            {
                "name": "haberler.com",
                "url": "https://www.haberler.com/",
                "xpaths": {
                    "card": "//div[contains(@class, 'manset-item') or contains(@class, 'hbBox')]",
                    "title": ".//a[contains(@class, 'hbBoxTitle')]//text() | .//h2//text() | .//h3//text()",
                    "spot": ".//p[contains(@class, 'hbBoxSpot')]//text() | .//p//text()",
                    "news_url": ".//a/@href",
                    "image_url": ".//img/@src | .//img/@data-src",
                    "content_body": "//div[contains(@class, 'hbDetailText')]//p"
                }
            },
            {
                "name": "sondakika.com",
                "url": "https://www.sondakika.com/",
                "xpaths": {
                    "card": "//li[contains(@class, 'sdn-recent-post-item')] | //div[contains(@class, 'sdn-box')]",
                    "title": ".//span[contains(@class, 'sdn-title')]//text() | .//h3//text()",
                    "spot": ".//span[contains(@class, 'sdn-title')]//text()",
                    "news_url": ".//a/@href",
                    "image_url": ".//img/@src | .//img/@data-src",
                    "content_body": "//div[contains(@class, 'sdn-content')]//p | //article//p"
                }
            },
            {
                "name": "milliyet.com.tr",
                "url": "https://www.milliyet.com.tr/",
                "xpaths": {
                    "card": "//div[contains(@class, 'cat-card')] | //div[contains(@class, 'news-card')]",
                    "title": ".//span[contains(@class, 'cat-card__title')]//text() | .//strong//text()",
                    "spot": ".//span[contains(@class, 'cat-card__spot')]//text() | .//p//text()",
                    "news_url": ".//a/@href",
                    "image_url": ".//img/@src | .//img/@data-src",
                    "content_body": "//div[contains(@class, 'article-content')]//p"
                }
            },
            {
                "name": "hurriyet.com.tr",
                "url": "https://www.hurriyet.com.tr/",
                "xpaths": {
                    "card": "//div[contains(@class, 'swiper-slide')] | //a[contains(@class, 'news-card')]",
                    "title": ".//span[contains(@class, 'title')]//text() | .//h3//text() | .//h2//text()",
                    "spot": ".//p//text() | .//span[contains(@class, 'spot')]//text()",
                    "news_url": ".//a/@href | .//@href",
                    "image_url": ".//img/@src | .//img/@data-src",
                    "content_body": "//div[contains(@class, 'news-content')]//p"
                }
            },
            {
                "name": "trthaber.com",
                "url": "https://www.trthaber.com/",
                "xpaths": {
                    "card": "//div[contains(@class, 'standard-card')] | //div[contains(@class, 'site-hero-card')]",
                    "title": ".//div[contains(@class, 'title')]//text() | .//h3//text()",
                    "spot": ".//div[contains(@class, 'description')]//text() | .//p//text()",
                    "news_url": ".//a/@href",
                    "image_url": ".//img/@src | .//img/@data-src",
                    "content_body": "//div[contains(@class, 'news-content')]//p | //div[contains(@class, 'body-text')]//p"
                }
            }
        ]

        all_news = []

        # Tek bir crawler nesnesi ile döngü
        for site in sites_to_crawl:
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