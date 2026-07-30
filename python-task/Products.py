import sys
import json
import requests

class Products:
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/115.0.0.0 Safari/537.36"
        )
    }

    def __init__(self, timeout=10):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)

    def fetch_products(self, endpoint_config):
        name = endpoint_config.get("name", "Bilinmeyen Servis")
        url = endpoint_config.get("url", "")
        limit = endpoint_config.get("limit", 10)

        print(f"[{name}] Ürünler çekiliyor: {url}")
        
        try:
            params = {"limit": limit} if "limit" not in url else {}
            response = self.session.get(url, params=params, timeout=self.timeout)
            
            if response.status_code != 200:
                print(f"[{name}] Bağlantı başarısız! HTTP Kodu: {response.status_code}")
                return []

            data = response.json()

            raw_products = data.get("products", []) if "products" in data else [data]

            formatted_products = []
            for item in raw_products:
                formatted_products.append({
                    "source": name,
                    "id": item.get("id"),
                    "title": item.get("title"),
                    "description": item.get("description"),
                    "category": item.get("category"),
                    "price": item.get("price"),
                    "rating": item.get("rating"),
                    "stock": item.get("stock"),
                    "thumbnail": item.get("thumbnail")
                })

            print(f"[{name}] Toplam {len(formatted_products)} adet ürün çekildi.")
            return formatted_products

        except requests.RequestException as e:
            print(f"[{name}] İstek hatası: {e}")
            return []

    def save_to_json(self, data, filename="products.json"):
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            print(f"[save_to_json] Veriler başarıyla '{filename}' dosyasına kaydedildi.")
        except Exception as e:
            print(f"[save_to_json] Hata oluştu: {e}")


def main():
    argumentList = sys.argv[1:]

    if len(argumentList) > 0 and argumentList[0].lower() == "products":
        products_service = Products()

        endpoints_to_fetch = [
            {
                "name": "Genel Ürün Listesi (İlk 5)",
                "url": "https://dummyjson.com/products",
                "limit": 5
            },
            {
                "name": "Akıllı Telefon Kategorisi",
                "url": "https://dummyjson.com/products/category/smartphones",
                "limit": 5
            },
            {
                "name": "Arama: Laptop",
                "url": "https://dummyjson.com/products/search?q=phone",
                "limit": 5
            }
        ]

        all_products = []

        for endpoint in endpoints_to_fetch:
            print(f"\n--- {endpoint['name']} Çekiliyor ---")
            products_data = products_service.fetch_products(endpoint)
            if products_data:
                all_products.extend(products_data)

        if all_products:
            products_service.save_to_json(all_products, "products.json")
            print(f"\nTüm servislerden toplam {len(all_products)} ürün 'products.json' dosyasına yazıldı.")
        else:
            print("\nÜrün verisine ulaşılamadı.")

    else:
        print("Lütfen 'py Products.py products' komutunu kullanın.")

if __name__ == "__main__":
    main()