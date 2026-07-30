import requests
from lxml import html

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
}

sites = [
    ("haberler.com", "https://www.haberler.com/"),
    ("sondakika.com", "https://www.sondakika.com/"),
    ("milliyet.com.tr", "https://www.milliyet.com.tr/"),
    ("hurriyet.com.tr", "https://www.hurriyet.com.tr/"),
    ("trthaber.com", "https://www.trthaber.com/"),
]

for name, url in sites:
    print(f"\n{'='*60}\n{name}: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        print(f"status: {r.status_code}, size: {len(r.content)}")
        tree = html.fromstring(r.content)
        test_xpaths = [
            "//article",
            "//div[contains(@class, 'hbBox')]",
            "//div[contains(@class, 'news')]",
            "//div[contains(@class, 'card')]",
            "//li[contains(@class, 'item')]",
            "//a[contains(@class, 'title')]",
            "//h2/a",
            "//h3/a",
        ]
        for xp in test_xpaths:
            found = tree.xpath(xp)
            if found:
                print(f"  {xp}: {len(found)}")
    except Exception as e:
        print(f"  ERROR: {e}")
