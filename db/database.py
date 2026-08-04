import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    try:
        # Doğrudan DATABASE_URL ile tek satırda bağlantı kurabilirsin
        conn = psycopg2.connect(os.getenv("DATABASE_URL"))
        print("Veritabanına bağlantı başarılı")
        return conn
    except Exception as e:
        print("Bağlantı hatası:", e)
        return None
