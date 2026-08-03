import json
from core.config import NEWS_JSON_PATH


class ListNewsInteractive:

    def __init__(self):
        pass

    def list_news_interactive(self):
        """Kullanıcıdan domain isteyip kaydedilen JSON verisinden o siteye ait haberleri listeler."""
        try:
            with open(NEWS_JSON_PATH, "r", encoding="utf-8") as f:
                all_news = json.load(f)
        except FileNotFoundError:
            print(
                f"\n[HATA] '{NEWS_JSON_PATH}' dosyası bulunamadı! Önce 'python main.py webcrawler' komutu ile haber taraması yapmalısın."
            )
            return
        except Exception as e:
            print(f"\n[HATA] Dosya okunamadı: {e}")
            return

        if not all_news:
            print("\n[BİLGİ] Kayıtlı hiç haber bulunmuyor.")
            return

        print("\n--- HABER LİSTELEME ---")
        target_domain = (
            input(
                "Hangi domainden haber istiyorsun? (Örn: trthaber, hurriyet, haberler): ")
            .strip()
            .lower()
        )

        if not target_domain:
            print("[UYARI] Domain boş bırakılamaz.")
            return

        matched_news = []

        if isinstance(all_news, dict):
            for site_name, news_list in all_news.items():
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

        if matched_news:
            print(
                f"\n[{target_domain}] aramasına ait {len(matched_news)} haber bulundu:\n"
                + "=" * 60
            )
            for idx, news in enumerate(matched_news, 1):
                print(f"{idx}. Başlık : {news.get('title')}")
                print(f"   Özet   : {news.get('spot')}")
                print(f"   Tarih  : {news.get('news_date')}")
                print(f"   Link   : {news.get('news_url')}")
                print("-" * 60)
        else:
            print(
                f"\n[{target_domain}] aramasına ait kayıtlı bir haber bulunamadı."
            )
