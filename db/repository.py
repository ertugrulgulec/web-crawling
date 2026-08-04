import psycopg2
import os
from dotenv import load_dotenv

# .env dosyasını yüklüyoruz
load_dotenv()


def get_db_connection():
    """Veritabanı bağlantısı açar."""
    return psycopg2.connect(os.getenv("DATABASE_URL"))


def save_articles_to_db(success_list, site_name):
    """
    Crawler'ın bulduğu başarılı haberleri PostgreSQL veritabanına kaydeder.
    'ON CONFLICT (url) DO NOTHING' sayesinde aynı haber tekrar eklenmez.
    """
    if not success_list:
        print(f"[{site_name}] Veritabanına kaydedilecek haber yok.")
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    # PostgreSQL Standartlarına uygun INSERT sorgusu
    insert_query = """
    INSERT INTO articles (title, spot, content, url, site_name, status)
    VALUES (%s, %s, %s, %s, %s, 'success')
    ON CONFLICT (url) DO NOTHING;
    """

    saved_count = 0
    try:
        for article in success_list:
            cursor.execute(insert_query, (
                article.get("title"),
                article.get("spot"),
                article.get("content"),
                article.get("url"),
                site_name
            ))
            # Eğer haber gerçekten veritabanına eklendiyse (yani çifte kayıt değilse) sayacı artır
            if cursor.rowcount > 0:
                saved_count += 1

        conn.commit()
        print(
            f"[{site_name}] {saved_count} adet yeni haber PostgreSQL veritabanına kaydedildi! 🚀")

    except Exception as e:
        conn.rollback()
        print(f"[{site_name}] Veritabanına kayıt sırasında HATA oluştu: {e}")

    finally:
        cursor.close()
        conn.close()
