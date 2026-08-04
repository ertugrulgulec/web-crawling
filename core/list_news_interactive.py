from db.repository import get_db_connection


class ListNewsInteractive:

    def __init__(self):
        pass

    def list_news_interactive(self):
        """Kullanıcıdan domain isteyip PostgreSQL veritabanından o siteye ait haberleri listeler."""

        print("\n--- HABER LİSTELEME ---")
        target_domain = (
            input("Hangi domainden haber istiyorsun? (Örn: bbc, trthaber, hurriyet): ")
            .strip()
            .lower()
        )

        if not target_domain:
            print("[UYARI] Domain boş bırakılamaz.")
            return

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # Domains ve Articles tablolarını joinleyerek kullanıcının istediği domain adını arıyoruz
            query = """
                SELECT a.title, a.spot, a.url, a.news_date, d.name 
                FROM articles a
                JOIN domains d ON a.domain_id = d.id
                WHERE LOWER(d.name) LIKE %s OR LOWER(a.url) LIKE %s
                ORDER BY a.id DESC;
            """
            search_pattern = f"%{target_domain}%"
            cursor.execute(query, (search_pattern, search_pattern))
            rows = cursor.fetchall()

        except Exception as e:
            print(f"\n[HATA] Veritabanından veri çekilirken hata oluştu: {e}")
            return
        finally:
            cursor.close()
            conn.close()

        if not rows:
            print(
                f"\n[{target_domain}] aramasına ait kayıtlı bir haber bulunamadı.")
            return

        print(
            f"\n[{target_domain}] aramasına ait {len(rows)} haber bulundu:\n"
            + "=" * 60
        )
        for idx, row in enumerate(rows, 1):
            title, spot, url, news_date, site_name = row
            print(f"{idx}. Site   : {site_name}")
            print(f"   Başlık : {title}")
            print(f"   Özet   : {spot}")
            print(f"   Tarih  : {news_date}")
            print(f"   Link   : {url}")
            print("-" * 60)
