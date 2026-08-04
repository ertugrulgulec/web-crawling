from db.database import get_db_connection


def get_active_sites_from_db():
    """
    Veritabanındaki domains ve xpaths tablolarını birleştirerek 
    taranacak sitelerin listesini ve kazıma kurallarını dinamik olarak döndürür.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        query = """
            SELECT d.id, d.name, d.url, 
                   x.news_url_list, x.title, x.spot, x.content_body, x.image_url, x.news_date
            FROM domains d
            LEFT JOIN xpaths x ON d.id = x.domain_id
        """
        cursor.execute(query)
        rows = cursor.fetchall()

        sites = []
        for row in rows:
            domain_id, name, url, news_url_list, title, spot, content_body, image_url, news_date = row
            sites.append({
                "domain_id": domain_id,
                "name": name,
                "url": url,
                "xpaths": {
                    "news_url_list": news_url_list,
                    "title": title,
                    "spot": spot,
                    "content_body": content_body,
                    "image_url": image_url,
                    "news_date": news_date
                }
            })
        return sites
    except Exception as e:
        print(f"[HATA] Siteler veritabanından çekilirken hata oluştu: {e}")
        return []
    finally:
        cursor.close()
        conn.close()


def save_articles_to_db(success_list, domain_id, site_name):
    """
    Haberleri veritabanına kaydeder.
    Eğer haber (URL) zaten varsa, içeriğini, başlığını ve güncellenme tarihini (updated_at) günceller.
    Duplike (çift) veri oluşmasını %100 engeller.
    """
    if not success_list:
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    # UPSERT: Varsa Güncelle, Yoksa Ekle
    upsert_query = """
    INSERT INTO articles (domain_id, title, spot, content, url, news_date, updated_at)
    VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
    ON CONFLICT (url) 
    DO UPDATE SET 
        title = EXCLUDED.title,
        spot = EXCLUDED.spot,
        content = EXCLUDED.content,
        news_date = EXCLUDED.news_date,
        updated_at = CURRENT_TIMESTAMP;
    """

    saved_count = 0

    try:
        for article in success_list:
            article_url = article.get("url") or article.get("news_url")

            cursor.execute(upsert_query, (
                domain_id,
                article.get("title"),
                article.get("spot"),
                article.get("content"),
                article_url,
                article.get("news_date")
            ))

            if cursor.rowcount > 0:
                saved_count += 1

        conn.commit()
        print(
            f"[{site_name}] {saved_count} haber DB'ye işlendi. (Eklendi veya Güncellendi)")

    except Exception as e:
        conn.rollback()
        print(f"[{site_name}] Veritabanına kayıt sırasında HATA oluştu: {e}")

    finally:
        cursor.close()
        conn.close()
