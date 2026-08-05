import os
import psycopg2
from psycopg2 import pool
from contextlib import contextmanager
from dotenv import load_dotenv

load_dotenv()

# Singleton Connection Pool nesnesi
_connection_pool = None


def init_connection_pool(minconn=1, maxconn=10):
    """
    Veritabanı bağlantı havuzunu (ThreadedConnectionPool) başlatır.
    """
    global _connection_pool
    if _connection_pool is None or _connection_pool.closed:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise ValueError(
                "[HATA] .env dosyasında 'DATABASE_URL' değişkeni tanımlanmamış."
            )
        _connection_pool = pool.ThreadedConnectionPool(
            minconn, maxconn, dsn=database_url
        )
    return _connection_pool


@contextmanager
def get_db_connection():
    """
    Bağlantı havuzundan (Connection Pool) bir veritabanı bağlantısı sağlar.
    'with' bloğu sonunda bağlantıyı otomatik olarak havuza iade eder.
    
    Kullanım:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(...)
    """
    global _connection_pool
    if _connection_pool is None or _connection_pool.closed:
        init_connection_pool()

    conn = _connection_pool.getconn()
    try:
        yield conn
    finally:
        if _connection_pool and not _connection_pool.closed:
            _connection_pool.putconn(conn)


def close_connection_pool():
    """
    Uygulama kapanırken tüm havuzdaki veritabanı bağlantılarını temiz kapatır.
    """
    global _connection_pool
    if _connection_pool and not _connection_pool.closed:
        _connection_pool.closeall()
        _connection_pool = None
