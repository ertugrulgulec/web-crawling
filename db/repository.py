from db.database import get_db_connection


def get_active_sites_from_db():
    """
    Veritabanındaki urls, domains ve domain_xpaths tablolarını birleştirerek 
    taranacak URL'lerin listesini ve kazıma kurallarını dinamik olarak döndürür.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        query = """
            SELECT u.id AS url_id, u.url, d.id AS domain_id, d.name, 
                   x.news_url_list, x.title, x.spot, x.content_body, x.image_url, x.news_date
            FROM urls u
            JOIN domains d ON u.domain_id = d.id
            LEFT JOIN domain_xpaths x ON d.id = x.domain_id
        """
        cursor.execute(query)
        rows = cursor.fetchall()

        sites = []
        for row in rows:
            url_id, url, domain_id, name, news_url_list, title, spot, content_body, image_url, news_date = row
            sites.append({
                "url_id": url_id,
                "url": url,
                "domain_id": domain_id,
                "name": name,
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


def get_active_sites_from_db():
    """
    Veritabanındaki domains, urls ve domain_xpaths tablolarını birleştirerek 
    taranacak sitelerin alt linklerini ve kazıma kurallarını dinamik olarak döndürür.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        query = """
            SELECT d.id AS domain_id, d.name, u.id AS url_id, u.url, 
                   x.news_url_list, x.title, x.spot, x.content_body, x.image_url, x.news_date
            FROM domains d
            JOIN urls u ON d.id = u.domain_id
            LEFT JOIN domain_xpaths x ON d.id = x.domain_id
        """
        cursor.execute(query)
        rows = cursor.fetchall()

        sites = []
        for row in rows:
            domain_id, name, url_id, url, news_url_list, title, spot, content_body, image_url, news_date = row
            sites.append({
                "domain_id": domain_id,
                "url_id": url_id,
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


def save_news_to_db(success_list, domain_id, url_id, site_name):
    """
    Haberleri news veritabanı tablosuna kaydeder.
    Eğer haber (news_url) zaten varsa, içeriğini, başlığını ve güncellenme tarihini (updated_at) günceller.
    Duplike (çift) veri oluşmasını %100 engeller.
    """
    if not success_list:
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    # UPSERT: Varsa Güncelle, Yoksa Ekle
    upsert_query = """
    INSERT INTO news (domain_id, url_id, title, spot, content, news_url, news_date, updated_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
    ON CONFLICT (news_url) 
    DO UPDATE SET 
        domain_id = EXCLUDED.domain_id,
        url_id = EXCLUDED.url_id,
        title = EXCLUDED.title,
        spot = EXCLUDED.spot,
        content = EXCLUDED.content,
        news_date = EXCLUDED.news_date,
        updated_at = CURRENT_TIMESTAMP;
    """

    saved_count = 0

    try:
        for article in success_list:
            news_url = article.get("news_url") or article.get("url")

            cursor.execute(upsert_query, (
                domain_id,
                url_id,
                article.get("title"),
                article.get("spot"),
                article.get("content"),
                news_url,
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


# Geriye dönük uyumluluk için alias
save_articles_to_db = save_news_to_db


def save_errors_to_db(error_list, domain_id, url_id):
    """
    Tarama sırasında oluşan hataları error_logs tablosuna kaydeder.
    """
    if not error_list:
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    insert_query = """
    INSERT INTO error_logs (domain_id, url_id, news_url, issue)
    VALUES (%s, %s, %s, %s)
    """

    try:
        for err in error_list:
            cursor.execute(insert_query, (
                domain_id,
                url_id,
                err.get("news_url"),
                err.get("issue")
            ))
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"[HATA] Loglar veritabanına yazılamadı: {e}")
    finally:
        cursor.close()
        conn.close()
