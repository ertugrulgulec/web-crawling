import json
import time
import pika
from core.config import (
    RABBITMQ_HOST,
    RABBITMQ_PORT,
    RABBITMQ_USER,
    RABBITMQ_PASSWORD,
    RABBITMQ_QUEUE
)


class RabbitMQPublisher:
    """
    Dayanıklı (resilient) ve yenilenen bağlantı (retry) mekanizmasına sahip
    RabbitMQ mesaj yayımcısı (publisher). Mesajlar kalıcı (delivery_mode=2)
    olarak 'news_queue' kuyruğuna aktarılır.
    """

    def __init__(self, max_retries=5, retry_delay=3):
        self.host = RABBITMQ_HOST
        self.port = RABBITMQ_PORT
        self.user = RABBITMQ_USER
        self.password = RABBITMQ_PASSWORD
        self.queue = RABBITMQ_QUEUE
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.connection = None
        self.channel = None

    def connect(self):
        """RabbitMQ sunucusuna retry mantığıyla bağlanır."""
        retries = 0
        credentials = pika.PlainCredentials(self.user, self.password)
        parameters = pika.ConnectionParameters(
            host=self.host,
            port=self.port,
            credentials=credentials,
            connection_attempts=3,
            retry_delay=2,
            heartbeat=60
        )

        while retries < self.max_retries:
            try:
                print(f"[RabbitMQ] Bağlantı kuruluyor -> {self.host}:{self.port} (Deneme {retries + 1}/{self.max_retries})")
                self.connection = pika.BlockingConnection(parameters)
                self.channel = self.connection.channel()

                # Kuyruğu durable (kalıcı) olarak tanımlıyoruz
                self.channel.queue_declare(queue=self.queue, durable=True)
                print(f"[RabbitMQ] '{self.queue}' kuyruğuna başarıyla bağlandı.")
                return True
            except Exception as e:
                retries += 1
                print(f"[RabbitMQ HATA] Bağlantı kurulamadı: {e}. {self.retry_delay} saniye sonra tekrar denenecek...")
                time.sleep(self.retry_delay)

        print("[RabbitMQ HATA] Maksimum yeniden bağlanma denemesi aşıldı. RabbitMQ bağlantısı kurulamadı.")
        return False

    def publish_news(self, news_item: dict) -> bool:
        """
        Tekil haber verisini JSON formatında 'delivery_mode=2' (persistent) olarak kuyruğa aktarır.
        """
        if not self.channel or self.connection.is_closed:
            connected = self.connect()
            if not connected:
                return False

        try:
            payload = json.dumps(news_item, ensure_ascii=False)
            
            # delivery_mode=2 (pika.DeliveryMode.Persistent) ile kalıcı mesaj
            properties = pika.BasicProperties(
                delivery_mode=2,
                content_type='application/json'
            )

            self.channel.basic_publish(
                exchange='',
                routing_key=self.queue,
                body=payload.encode('utf-8'),
                properties=properties
            )
            return True
        except Exception as e:
            print(f"[RabbitMQ HATA] Mesaj fırlatılırken hata oluştu: {e}")
            # Bağlantıyı sıfırlayıp bir kez retry deneyelim
            if self.connect():
                try:
                    self.channel.basic_publish(
                        exchange='',
                        routing_key=self.queue,
                        body=json.dumps(news_item, ensure_ascii=False).encode('utf-8'),
                        properties=pika.BasicProperties(delivery_mode=2, content_type='application/json')
                    )
                    return True
                except Exception as retry_err:
                    print(f"[RabbitMQ HATA] Retry sonrası da mesaj fırlatılamadı: {retry_err}")
            return False

    def publish_batch(self, news_list: list) -> int:
        """Haber listesini sırayla kuyruğa fırlatır ve fırlatılan sayıyı döner."""
        if not news_list:
            return 0

        published_count = 0
        for item in news_list:
            if self.publish_news(item):
                published_count += 1

        print(f"[RabbitMQ] Toplam {published_count}/{len(news_list)} haber mesajı '{self.queue}' kuyruğuna aktarıldı.")
        return published_count

    def close(self):
        """Bağlantıyı güvenli şekilde kapatır."""
        try:
            if self.connection and not self.connection.is_closed:
                self.connection.close()
                print("[RabbitMQ] Bağlantı kapatıldı.")
        except Exception as e:
            print(f"[RabbitMQ BİLGİ] Bağlantı kapatılırken uyarı: {e}")
