import json
from datetime import datetime
from urllib.parse import urljoin
from lxml import html
import requests


class ListNewsInteractive:

    def __init__(self):
        pass

    def list_news_interactive(self, json_filename="data/news.json"):
        """Kullanıcıdan domain isteyip kaydedilen JSON verisinden o siteye ait haberleri listeler."""
        try:
            with open(json_filename, "r", encoding="utf-8") as f:
                all_news = json.load(f)
        except FileNotFoundError:
            print(
                f"\n[HATA] '{json_filename}' dosyası bulunamadı! Önce 'python main.py webcrawler' komutu ile haber taraması yapmalısın."
            )
            return
        except Exception as e:
            print(f"\n[HATA] Dosya okunamadı: {e}")
            return

        if not all_news:
            print("\n[BİLGİ] Kayıtlı hiç haber bulunmuyor.")
            return

        # Kullanıcıdan hangi domaini istediğini soralım
        print("\n---HABER LİSTELEME---")
        target_domain = (
            input("Hangi domainden haber istiyorsun? (Örn: trthaber, hurriyet): ")
            .strip()
            .lower()
        )

        if not target_domain:
            print("[UYARI] Domain boş bırakılamaz.")
            return

        matched_news = []

        # JSON yapısı sözlük (grouped_success) formatında kaydedildiği için buraları tarıyoruz
        if isinstance(all_news, dict):
            for site_name, news_list in all_news.items():
                # Eğer sitenin adı veya haberin URL'si girilen domaini içeriyorsa al
                if target_domain in site_name.lower():
                    matched_news.extend(news_list)
                else:
                    for news in news_list:
                        if target_domain in news.get("news_url", "").lower():
                            matched_news.append(news)
        elif isinstance(all_news, list):
            for news in all_news:
                if target_domain in news.get("news_url", "").lower():
                    matched_news.append(news)

        # Sonuçları ekrana bastıralım
        if matched_news:
            print(
                f"\n[{target_domain}] aramasına ait {len(matched_news)} haber bulundu:\n"
                + "=" * 50
            )
            for idx, news in enumerate(matched_news, 1):
                print(f"{idx}. Başlık : {news.get('title')}")
                print(f"   Özet   : {news.get('spot')}")
                print(f"   Tarih  : {news.get('news_date')}")
                print(f"   Link   : {news.get('news_url')}")
                print("-" * 50)
        else:
            print(
                f"\n[{target_domain}] aramasına ait kayıtlı bir haber bulunamadı. (news.json içinde bu isim geçmiyor olabilir)"
            )
