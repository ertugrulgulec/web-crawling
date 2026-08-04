-- Database Schema for News Web Crawler

-- 1. Domains Table: Web sitesi bilgilerini tutar
CREATE TABLE IF NOT EXISTS domains (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    url VARCHAR(512) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. XPaths Table: Kazıma kurallarını tutar (domains tablosuna bağlıdır)
CREATE TABLE IF NOT EXISTS xpaths (
    id SERIAL PRIMARY KEY,
    domain_id INT UNIQUE REFERENCES domains(id) ON DELETE CASCADE,
    news_url_list VARCHAR(1024),
    title VARCHAR(1024),
    spot VARCHAR(1024),
    content_body VARCHAR(1024),
    image_url VARCHAR(1024),
    news_date VARCHAR(1024)
);

-- 3. Articles Table: Çekilen haberleri tutar
CREATE TABLE IF NOT EXISTS articles (
    id SERIAL PRIMARY KEY,
    domain_id INT REFERENCES domains(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    spot TEXT,
    content TEXT,
    url VARCHAR(2048) UNIQUE NOT NULL,
    news_date TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indeksler (Arama performansını artırmak için)
CREATE INDEX IF NOT EXISTS idx_articles_domain_id ON articles(domain_id);
CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url);
