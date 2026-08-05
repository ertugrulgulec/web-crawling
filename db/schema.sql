-- Database Schema for News Web Crawler

-- 1. Domains Table: Web sitesi ana bilgilerini tutar
CREATE TABLE IF NOT EXISTS domains (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. URLs Table: Her domaine ait taranacak hedef URL'leri tutar (1-to-many ilişki)
CREATE TABLE IF NOT EXISTS urls (
    id SERIAL PRIMARY KEY,
    domain_id INT REFERENCES domains(id) ON DELETE CASCADE,
    url VARCHAR(2048) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Domain XPaths Table: Kazıma kurallarını tutar (domains tablosuna bağlıdır)
CREATE TABLE IF NOT EXISTS domain_xpaths (
    id SERIAL PRIMARY KEY,
    domain_id INT UNIQUE REFERENCES domains(id) ON DELETE CASCADE,
    news_url_list VARCHAR(1024),
    title VARCHAR(1024),
    spot VARCHAR(1024),
    content_body VARCHAR(1024),
    image_url VARCHAR(1024),
    news_date VARCHAR(1024)
);

-- 4. News Table: Çekilen haberleri tutar
CREATE TABLE IF NOT EXISTS news (
    id SERIAL PRIMARY KEY,
    domain_id INT REFERENCES domains(id) ON DELETE SET NULL,
    url_id INT REFERENCES urls(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    spot TEXT,
    content TEXT,
    news_url VARCHAR(2048) UNIQUE NOT NULL,
    news_date TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Error Logs Table: Tarama sırasında oluşan hataları tutar (JSON yerine)
CREATE TABLE IF NOT EXISTS error_logs (
    id SERIAL PRIMARY KEY,
    domain_id INT REFERENCES domains(id) ON DELETE CASCADE,
    url_id INT REFERENCES urls(id) ON DELETE CASCADE,
    news_url VARCHAR(2048),
    issue TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indeksler (Arama performansını artırmak için)
CREATE INDEX IF NOT EXISTS idx_urls_domain_id ON urls(domain_id);
CREATE INDEX IF NOT EXISTS idx_news_domain_id ON news(domain_id);
CREATE INDEX IF NOT EXISTS idx_news_url_id ON news(url_id);
CREATE INDEX IF NOT EXISTS idx_news_news_url ON news(news_url);
CREATE INDEX IF NOT EXISTS idx_error_logs_domain_id ON error_logs(domain_id);