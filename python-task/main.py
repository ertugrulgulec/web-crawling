import sys
from WebCrawler import WebCrawler


def main():
    argumentList = sys.argv[1:]

    if len(argumentList) > 0 and argumentList[0].lower() == "webcrawler":
        crawler = WebCrawler()

        sites_to_crawl = [
            {
                "name": "haberler.com",
                "url": "https://www.haberler.com/",
                "xpaths": {
                    "news_url_list": "//div[contains(@class, 'hbBox')]//a/@href | //main//a/@href",
                    "title": "//h1//text() | //meta[@property='og:title']/@content",
                    "spot": "//h2[contains(@class, 'spot')]//text() | //meta[@property='og:description']/@content",
                    "image_url": "//meta[@property='og:image']/@content",
                    "content_body": "//div[contains(@class, 'hbDetailText')]//p | //article//p",
                },
            },
            {
                "name": "sondakika.com",
                "url": "https://www.sondakika.com/",
                "xpaths": {
                    "news_url_list": "//ul[contains(@class, 'news-list')]//a/@href | //div[contains(@class, 'news')]//a/@href | //a/@href",
                    "title": "//h1//text() | //meta[@property='og:title']/@content",
                    "spot": "//meta[@property='og:description']/@content | //h2//text()",
                    "image_url": "//meta[@property='og:image']/@content",
                    "content_body": "//div[contains(@class, 'sdn-content')]//p | //div[contains(@class, 'haber-metni')]//p | //article//p",
                },
            },
            {
                "name": "milliyet.com.tr",
                "url": "https://www.milliyet.com.tr/son-dakika-haberleri/",
                "xpaths": {
                    "news_url_list": "//div[contains(@class, 'cat-card')]//a/@href | //a/@href",
                    "title": "//h1//text() | //meta[@property='og:title']/@content",
                    "spot": "//meta[@property='og:description']/@content | //h2//text()",
                    "image_url": "//meta[@property='og:image']/@content",
                    "content_body": "//div[contains(@class, 'article-content')]//p | //div[contains(@class, 'news-content')]//p | //article//p",
                },
            },
            {
                "name": "hurriyet.com.tr",
                "url": "https://www.hurriyet.com.tr/gundem/",
                "xpaths": {
                    "news_url_list": "//div[contains(@class, 'news-card')]//a/@href | //a/@href",
                    "title": "//h1//text() | //meta[@property='og:title']/@content",
                    "spot": "//meta[@property='og:description']/@content | //h2//text()",
                    "image_url": "//meta[@property='og:image']/@content",
                    "content_body": "//div[contains(@class, 'news-content')]//p | //div[contains(@class, 'reading-time-content')]//p | //article//p",
                },
            },
            {
                "name": "trthaber.com",
                "url": "https://www.trthaber.com/son-dakika-haberleri/",
                "xpaths": {
                    "news_url_list": "//div[contains(@class, 'standard-card')]//a/@href | //a/@href",
                    "title": "//h1//text() | //meta[@property='og:title']/@content",
                    "spot": "//meta[@property='og:description']/@content | //h2//text()",
                    "image_url": "//meta[@property='og:image']/@content",
                    "content_body": "//div[contains(@class, 'news-content')]//p | //div[contains(@class, 'body-text')]//p | //article//p",
                },
            },
        ]

        # Sonuçların domain bazlı tutulacağı ana sözlük
        grouped_news = {}

        for site in sites_to_crawl:
            # Sitedeki işlemleri yap ve dönen listeyi al
            site_news = crawler.crawl_site(site)
            
            if site_news:
                # ADIM 5: Listeye Bu Domainin Altına Eklendi
                grouped_news[site["name"]] = site_news
                
            # ADIM 6: Döngü başa döner, diğer siteye geçer

        if grouped_news:
            crawler.save_to_json(grouped_news, "haberler.json")
        else:
            print("\nHiçbir siteden haber çekilemedi.")

    else:
        print("Lütfen 'py main.py webcrawler' komutunu kullanın.")


if __name__ == "__main__":
    main()