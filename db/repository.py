import psycopg2
import os
from dotenv import load_dotenv

# .env dosyasını yüklüyoruz
load_dotenv()


def get_db_connection():
    """Veritabanı bağlantısı açar."""
    return psycopg2.connect(os.getenv("DATABASE_URL"))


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

    # İŞTE ARKADAŞININ İSTEDİĞİ KISIM (UPSERT: Varsa Güncelle, Yoksa Ekle)
    # URL'yi Unique (Eşsiz) referans olarak alıyoruz.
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
    updated_count = 0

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

            # PostgreSQL'de INSERT yapıldıysa rowcount 1, UPDATE yapıldıysa rowcount genelde 1 veya 2 döner.
            # Biz basitçe işlem yapıldığını sayıyoruz.
            if cursor.rowcount > 0:
                saved_count += 1

        conn.commit()
        print(f"[{site_name}] Başarıyla DB'ye işlendi. (Eklendi veya Güncellendi)")

    except Exception as e:
        conn.rollback()
        print(f"[{site_name}] Veritabanına kayıt sırasında HATA oluştu: {e}")

    finally:
        cursor.close()
        conn.close()


def save_articles_to_db(success_list, domain_id, site_name):
    """
    Haberleri yeni 'articles' tablosuna 'domain_id' referansıyla kaydeder.
    site_name ve status alanları artık veritabanına GÖNDERİLMİYOR.
    """
    if not success_list:
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    # Yeni tablo yapımıza uygun SQL komutu
    insert_query = """
    INSERT INTO articles (domain_id, title, spot, content, url, news_date)
    VALUES (%s, %s, %s, %s, %s, %s)
    ON CONFLICT (url) DO NOTHING;
    """

    saved_count = 0
    try:
        for article in success_list:
            # url anahtarını garantili olarak al
            article_url = article.get("url") or article.get("news_url")

            cursor.execute(insert_query, (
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
            f"[{site_name}] {saved_count} yeni haber veritabanına başarıyla yazıldı! 🚀")

    except Exception as e:
        conn.rollback()
        print(f"[{site_name}] Veritabanına kayıt sırasında HATA oluştu: {e}")

    finally:
        cursor.close()
        conn.close()
