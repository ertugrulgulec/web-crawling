from db.database import get_db_connection


def get_active_sites_from_db():
    """
    Veritabanındaki domains, urls ve domain_xpaths tablolarını birleştirerek 
    taranacak sitelerin alt linklerini ve kazıma kurallarını dinamik olarak döndürür.
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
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


def save_news_to_db(success_list, domain_id, url_id, site_name):
    """
    Haberleri news veritabanı tablosuna kaydeder.
    Eğer haber (news_url) zaten varsa, içeriğini, başlığını ve güncellenme tarihini (updated_at) günceller.
    Duplike (çift) veri oluşmasını %100 engeller.
    """
    if not success_list:
        return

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
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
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
                print(f"[{site_name}] {saved_count} haber DB'ye işlendi. (Eklendi veya Güncellendi)")

    except Exception as e:
        print(f"[{site_name}] Veritabanına kayıt sırasında HATA oluştu: {e}")


# Geriye dönük uyumluluk için alias
save_articles_to_db = save_news_to_db


def save_errors_to_db(error_list, domain_id, url_id):
    """
    Tarama sırasında oluşan hataları error_logs tablosuna kaydeder.
    """
    if not error_list:
        return

    insert_query = """
    INSERT INTO error_logs (domain_id, url_id, news_url, issue)
    VALUES (%s, %s, %s, %s)
    """

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                for err in error_list:
                    cursor.execute(insert_query, (
                        domain_id,
                        url_id,
                        err.get("news_url"),
                        err.get("issue")
                    ))
                conn.commit()
    except Exception as e:
        print(f"[HATA] Loglar veritabanına yazılamadı: {e}")


def delete_old_news(days=2):
    """
    Belirtilen gün sayısından (varsayılan 2 gün) eski haberleri news tablosundan temizler.
    Tarih olarak news_date veya (boş ise) created_at dikkate alınır.
    """
    delete_query = f"""
    DELETE FROM news
    WHERE COALESCE(news_date, created_at) < NOW() - INTERVAL '{int(days)} days';
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(delete_query)
                deleted_count = cursor.rowcount
                conn.commit()
                print(f"[TEMİZLİK] {days} günden eski {deleted_count} adet haber veritabanından başarıyla temizlendi.")
                return deleted_count
    except Exception as e:
        print(f"[HATA] Eski haberler temizlenirken bir hata oluştu: {e}")
        return 0

