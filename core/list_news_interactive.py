from db.database import get_db_connection


class ListNewsInteractive:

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

        try:
            with get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # News, Domains ve URLs tablolarını birleştirerek kullanıcının aradığı domain adını veya haber linkini filtreliyoruz
                    query = """
                        SELECT n.title, n.spot, n.news_url, n.news_date, d.name, u.url AS target_url
                        FROM news n
                        LEFT JOIN domains d ON n.domain_id = d.id
                        LEFT JOIN urls u ON n.url_id = u.id
                        WHERE LOWER(d.name) LIKE %s OR LOWER(n.news_url) LIKE %s OR LOWER(u.url) LIKE %s
                        ORDER BY n.id DESC;
                    """
                    search_pattern = f"%{target_domain}%"
                    cursor.execute(query, (search_pattern, search_pattern, search_pattern))
                    rows = cursor.fetchall()

        except Exception as e:
            print(f"\n[HATA] Veritabanından veri çekilirken hata oluştu: {e}")
            return

        if not rows:
            print(
                f"\n[{target_domain}] aramasına ait kayıtlı bir haber bulunamadı.")
            return

        print(
            f"\n[{target_domain}] aramasına ait {len(rows)} haber bulundu:\n"
            + "=" * 60
        )
        for idx, row in enumerate(rows, 1):
            title, spot, news_url, news_date, site_name, target_url = row
            print(f"{idx}. Site        : {site_name}")
            print(f"   Tarama URL'i: {target_url}")
            print(f"   Başlık      : {title}")
            print(f"   Özet        : {spot}")
            print(f"   Tarih       : {news_date}")
            print(f"   Haber Linki : {news_url}")
            print("-" * 60)
