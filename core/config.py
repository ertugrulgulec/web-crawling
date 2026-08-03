# core/config.py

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
        "name": "bbc.com",
        "url": "https://www.bbc.com/",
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
        "name": "cnn.com",
        "url": "https://edition.cnn.com/",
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
        "name": "nbcnews.com",
        "url": "https://www.nbcnews.com/",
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
    },
    {
        "name": "euronews.com",
        "url": "https://www.euronews.com/"
    },
    {
        "name": "apnews.com",
        "url": "https://apnews.com/"
    }
]
