import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    """
    PostgreSQL veritabanı bağlantısı açar.
    Bağlantı kurulamama durumunda Exception fırlatır veya None döndürür.
    """
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError(
            "[HATA] .env dosyasında 'DATABASE_URL' değişkeni tanımlanmamış."
        )

    return psycopg2.connect(database_url)
