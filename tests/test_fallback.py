import os
import sys
from lxml import html

# Proje dizinini ekle
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.web_crawler import WebCrawler

def test_fallback_mechanism():
    crawler = WebCrawler()

    # Senaryo 1: DB XPath'i var ve çalışıyor
    html_content_1 = """
    <html>
      <head>
        <title>Sayfa Başlığı</title>
        <meta property="og:title" content="OG Başlığı" />
        <meta property="og:description" content="OG Özeti" />
      </head>
      <body>
        <h1 class="custom-title">Özel DB Başlığı</h1>
        <div class="custom-spot">Özel DB Özeti</div>
        <div class="custom-body">
          <p>Bu özel veritabanı kuralıyla çekilmiş detaylı haber içeriğidir ve 20 karakterden uzundur.</p>
        </div>
      </body>
    </html>
    """
    tree_1 = html.fromstring(html_content_1)
    db_xpaths_1 = {
        "title": "//h1[@class='custom-title']/text()",
        "spot": "//div[@class='custom-spot']/text()",
        "content_body": "//div[@class='custom-body']//p"
    }

    title_1 = crawler._extract_field_with_fallback(tree_1, db_xpaths_1, "title")
    spot_1 = crawler._extract_field_with_fallback(tree_1, db_xpaths_1, "spot")
    content_1 = crawler._extract_content_with_fallback(tree_1, db_xpaths_1)

    assert title_1 == "Özel DB Başlığı", f"Beklenen 'Özel DB Başlığı', Alınan: '{title_1}'"
    assert spot_1 == "Özel DB Özeti", f"Beklenen 'Özel DB Özeti', Alınan: '{spot_1}'"
    assert "özel veritabanı" in content_1, "İçerik DB kuralıyla çekilemedi"
    print("[OK] Senaryo 1 Basarili: DB XPath kurallari oncelikli olarak calisti.")

    # Senaryo 2: DB XPath'i yanlış/patlamış veya sonuç vermiyor -> Meta etiketlere (B Planı) geçiş
    html_content_2 = """
    <html>
      <head>
        <title>Normal Başlık</title>
        <meta property="og:title" content="OpenGraph Başlığı" />
        <meta property="og:description" content="OpenGraph Haber Özeti Açıklaması" />
        <meta property="og:image" content="https://example.com/image.jpg" />
        <meta property="article:published_time" content="2026-08-06T10:00:00Z" />
      </head>
      <body>
        <article>
          <p>Bu haber metni evrensel //p fallback kuralı ile çekilmiştir ve 20 karakterden fazladır.</p>
        </article>
      </body>
    </html>
    """
    tree_2 = html.fromstring(html_content_2)
    # Hatalı/olmayan DB XPath'leri
    db_xpaths_2 = {
        "title": "//h1[@class='non-existent-class']/text()",
        "spot": "//invalid[xpath///syntax!!",  # Hatalı XPath sözdizimi!
        "content_body": "//div[@id='wrong-id']//p"
    }

    title_2 = crawler._extract_field_with_fallback(tree_2, db_xpaths_2, "title")
    spot_2 = crawler._extract_field_with_fallback(tree_2, db_xpaths_2, "spot")
    image_2 = crawler._extract_field_with_fallback(tree_2, db_xpaths_2, "image_url")
    date_2 = crawler._extract_field_with_fallback(tree_2, db_xpaths_2, "news_date")
    content_2 = crawler._extract_content_with_fallback(tree_2, db_xpaths_2)

    assert title_2 == "OpenGraph Başlığı", f"Fallback Başlık Başarısız: '{title_2}'"
    assert spot_2 == "OpenGraph Haber Özeti Açıklaması", f"Fallback Spot Başarısız: '{spot_2}'"
    assert image_2 == "https://example.com/image.jpg", f"Fallback Image Başarısız: '{image_2}'"
    assert date_2 == "2026-08-06T10:00:00Z", f"Fallback Date Başarısız: '{date_2}'"
    assert "evrensel //p" in content_2, f"Fallback Content Başarısız: '{content_2}'"
    print("[OK] Senaryo 2 Basarili: Hatali/Bos DB XPath durumunda B Plani (Meta & HTML Fallback) sorunsuz devreye girdi.")

if __name__ == "__main__":
    test_fallback_mechanism()
