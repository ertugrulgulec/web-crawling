import os
import sys

# Proje ana dizinini sys.path'e ekliyoruz (tests klasöründen core/db modüllerine erişebilmek için)
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from lxml import html
from db.repository import get_active_sites_from_db

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

# Genel test edilecek XPath kalıpları
GENERAL_XPATHS = [
    "//article",
    "//div[contains(@class, 'hbBox')]",
    "//div[contains(@class, 'news')]",
    "//div[contains(@class, 'card')]",
    "//li[contains(@class, 'item')]",
    "//a[contains(@class, 'title')]",
    "//h2/a",
    "//h3/a",
]


def run_xpath_debug():
    """Veritabanındaki urls ve domain_xpaths verilerinin uyumluluğunu test eder."""
    sites_to_crawl = get_active_sites_from_db()

    if not sites_to_crawl:
        print("\n[UYARI] Test edilecek aktif URL bulunamadı (Veritabanı boş veya bağlantı kurulamadı).")
        return

    session = requests.Session()
    session.headers.update(HEADERS)

    for site in sites_to_crawl:
        name = site["name"]
        url = site["url"]
        custom_xpaths = site.get("xpaths", {})

        print(f"\n{'=' * 65}\n[TEST SİTESİ] {name} (URL ID: {site.get('url_id')}) -> {url}")

        try:
            r = session.get(url, timeout=15)
            print(
                f"Status Code: {r.status_code} | Boyut: {len(r.content)} bytes")

            if r.status_code != 200:
                print("  [UYARI] Sayfa çekilemedi!")
                continue

            tree = html.fromstring(r.content)

            # 1. Config/DB'de bu site için özel tanımlanmış XPath'leri dene
            if custom_xpaths:
                print("\n  --- Veritabanı (domain_xpaths) Tanımlı XPath Sonuçları ---")
                for key, xp in custom_xpaths.items():
                    if xp:
                        found = tree.xpath(xp)
                        print(f"    • [{key}] '{xp}': {len(found)} eşleşme")

            # 2. Genel XPath kalıplarını dene
            print("\n  --- Genel XPath Kalıp Sonuçları ---")
            for xp in GENERAL_XPATHS:
                found = tree.xpath(xp)
                if found:
                    print(f"    • '{xp}': {len(found)} eşleşme")

        except requests.RequestException as e:
            print(f"  [HATA] Bağlantı Hatası: {e}")
        except Exception as e:
            print(f"  [HATA] Beklenmeyen Hata: {e}")


if __name__ == "__main__":
    run_xpath_debug()
