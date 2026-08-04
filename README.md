# News Web Crawler

Python ve PostgreSQL kullanılarak geliştirilen dinamik bir web crawler projesi. Taranacak haber sitelerini ve onlara ait kuralları sabit dosyalardan (config) okumak yerine, doğrudan veritabanından çekerek çalışır.

## Özellikler

* Dinamik Yapı: Sisteme yeni bir haber sitesi eklemek veya mevcut bir sitenin kurallarını değiştirmek için koda müdahale etmeye gerek yoktur. Tüm işlemler veritabanındaki tablolar üzerinden yönetilir.
* Veri Tekrarını Önleme (Upsert): Kayıt işlemi sırasında `news_url` bazlı unique constraint ve ON CONFLICT DO UPDATE (Upsert) yapısı kullanılır. Önceden veritabanına eklenmiş bir haber tekrar tarandığında yeni kayıt oluşturulmaz, mevcut kaydın içeriği güncellenir.
* Esnek Veri Çıkarma: Haber verileri toplanırken önce meta etiketleri taranır. Veri bulunamaması durumunda otomatik olarak veritabanında tanımlanan HTML XPath kurallarına geçiş yapılır.
* Hata Yönetimi: Tarama esnasında zaman aşımına uğrayan veya yapısı bozuk olan linkler sistemin çalışmasını durdurmaz. Bu durumlar yakalanarak hatalar log dosyasına yazılır.

## Kullanılan Teknolojiler

* Python 3
* PostgreSQL
* requests
* lxml
* psycopg2
* python-dotenv

## Veritabanı Şeması

Sistem birbiriyle ilişkili 4 temel tablodan oluşmaktadır:
* **domains**: Taranacak web sitelerinin adını tutar (Örn: BBC, TRT Haber).
* **urls**: Her domaine ait taranacak hedef URL adreslerini tutar (`domains` tablosuna 1-to-many bağlıdır).
* **domain_xpaths**: Haber detaylarının (başlık, içerik, tarih, görsel) sayfadan hangi kurallarla çekileceğini belirler (`domains` tablosuna bağlıdır).
* **news**: Başarıyla çekilen haberlerin tutulduğu ana tablodur (`domains` ve `urls` tablolarına `domain_id` ve `url_id` ile bağlıdır).

## Kurulum ve Çalıştırma

1. Projeyi bilgisayarınıza indirin ve gerekli paketleri yükleyin:
```bash
pip install -r requirements.txt
```