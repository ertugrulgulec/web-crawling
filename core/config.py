import os
from dotenv import load_dotenv

load_dotenv()

# Dosya yolları merkezi olarak buradan yönetilir
ERRORS_JSON_PATH = "data/errors.json"

# Web Crawler için zaman aşımı (timeout) süreleri (saniye cinsinden)
DEFAULT_REQUEST_TIMEOUT = int(os.getenv("CRAWLER_REQUEST_TIMEOUT", "10"))
DEFAULT_DETAIL_TIMEOUT = int(os.getenv("CRAWLER_DETAIL_TIMEOUT", "15"))

# RabbitMQ Konfigürasyon Ayarları
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq-queue")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")
RABBITMQ_QUEUE = os.getenv("RABBITMQ_QUEUE", "news_queue")
