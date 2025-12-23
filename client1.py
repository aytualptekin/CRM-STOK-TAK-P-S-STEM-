"""
client1.py
Departman 1 için terminal tabanlı stok yönetim client uygulaması
Departman şifresi: 11
Yetkili kategoriler: Bilgisayar, Elektronik, Genel
"""

import socket
import json
import sys
from typing import Optional, Dict, Any, Tuple, List


# Server ayarları
SERVER_HOST = "localhost"
SERVER_PORT = 8888
BUFFER_SIZE = 4096
DEPARTMENT_ID = "11"
DEPARTMENT_NAME = "Departman 1"
ALLOWED_CATEGORIES = ["Bilgisayar", "Elektronik", "Genel"]


def validate_input(product_name: str, quantity_str: str, price_str: str = "0", category_name: str = "Genel") -> Tuple[bool, Optional[int], Optional[float], str]:
    """
    Kullanıcı girişlerini doğrular.
    """
    if not product_name or len(product_name.strip()) == 0:
        return False, None, None, "Ürün adı boş olamaz"
    
    if len(product_name) > 100:
        return False, None, None, "Ürün adı çok uzun (maksimum 100 karakter)"
    
    if not quantity_str or len(quantity_str.strip()) == 0:
        return False, None, None, "Stok miktarı boş olamaz"
    
    try:
        quantity = int(quantity_str)
    except ValueError:
        return False, None, None, "Stok miktarı geçerli bir sayı olmalı"
    
    if quantity < 0:
        return False, None, None, "Stok miktarı negatif olamaz"
    
    if quantity > 1000000:
        return False, None, None, "Stok miktarı çok büyük (maksimum 1.000.000)"
    
    try:
        if not price_str:
            price = 0.0
        else:
            price_clean = price_str.strip().upper()
            price_clean = price_clean.replace('TL', '').replace('₺', '').replace(',', '.').strip()
            
            if not price_clean:
                price = 0.0
            else:
                price = float(price_clean)
    except ValueError:
        return False, None, None, "Fiyat geçerli bir sayı olmalı (örn: 3500TL veya 3500)"
    
    if price < 0:
        return False, None, None, "Fiyat negatif olamaz"
    
    if price > 10000000:
        return False, None, None, "Fiyat çok büyük"
    
    return True, quantity, price, ""


def connect_to_server() -> Optional[socket.socket]:
    """
    Server'a bağlantı kurar.
    """
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(10)
        client_socket.connect((SERVER_HOST, SERVER_PORT))
        return client_socket
    except socket.timeout:
        print("[HATA] Server'a bağlanırken zaman aşımı oluştu.")
        return None
    except ConnectionRefusedError:
        print(f"[HATA] Server'a bağlanılamadı. ({SERVER_HOST}:{SERVER_PORT})")
        print("[İPUCU] Server'ın çalıştığından emin olun: python server.py")
        return None
    except Exception as e:
        print(f"[HATA] Bağlantı hatası: {e}")
        return None


def authenticate_department(client_socket: socket.socket) -> bool:
    """
    Departman şifresini server'a gönderir ve doğrular.
    """
    try:
        request_data = {
            "type": "department_auth",
            "department_id": DEPARTMENT_ID
        }
        
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        response_data = client_socket.recv(BUFFER_SIZE)
        
        if not response_data:
            print("[HATA] Server'dan yanıt alınamadı.")
            return False
        
        response = json.loads(response_data.decode('utf-8'))
        
        if response.get("success", False):
            print(f"[BAŞARILI] {DEPARTMENT_NAME} olarak giriş yapıldı.")
            if "allowed_categories" in response:
                print(f"[YETKİLİ KATEGORİLER] {', '.join(response['allowed_categories'])}")
            return True
        else:
            print(f"[HATA] {response.get('message', 'Bilinmeyen hata')}")
            return False
    
    except Exception as e:
        print(f"[HATA] Kimlik doğrulama hatası: {e}")
        return False


def get_department_products(client_socket: socket.socket) -> List[Dict[str, Any]]:
    """
    Departmanın daha önce girdiği ürünleri server'dan alır.
    
    Args:
        client_socket (socket.socket): Server socket bağlantısı
        
    Returns:
        List[Dict]: Ürün listesi
    """
    try:
        request_data = {
            "type": "get_department_products"
        }
        
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        response_data = client_socket.recv(BUFFER_SIZE)
        
        if not response_data:
            print("[UYARI] Server'dan yanıt alınamadı.")
            return []
        
        response = json.loads(response_data.decode('utf-8'))
        
        if response.get("success", False):
            products = response.get("products", [])
            return products
        else:
            error_msg = response.get("message", "Bilinmeyen hata")
            print(f"[UYARI] Ürün listesi alınamadı: {error_msg}")
            return []
    
    except json.JSONDecodeError as e:
        print(f"[HATA] Server yanıtı geçersiz JSON: {e}")
        return []
    except Exception as e:
        print(f"[HATA] Ürün listesi alınırken hata: {e}")
        return []


def get_product_stock(client_socket: socket.socket, product_name: str) -> Optional[int]:
    """
    Belirli bir ürünün mevcut stok miktarını server'dan alır.
    
    Args:
        client_socket (socket.socket): Server socket bağlantısı
        product_name (str): Ürün adı
        
    Returns:
        Optional[int]: Stok miktarı, bulunamazsa None
    """
    try:
        request_data = {
            "type": "get_stock",
            "product_name": product_name.strip()
        }
        
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        response_data = client_socket.recv(BUFFER_SIZE)
        
        if not response_data:
            return None
        
        response = json.loads(response_data.decode('utf-8'))
        
        if response.get("success", False):
            return response.get("quantity", None)
        else:
            return None
    
    except Exception as e:
        return None


def send_stock_update(client_socket: socket.socket, product_name: str, quantity: int, category_name: str, price: float) -> Optional[Dict[str, Any]]:
    """
    Server'a stok güncelleme isteği gönderir.
    """
    try:
        request_data = {
            "product_name": product_name.strip(),
            "quantity": quantity,
            "category_name": category_name,
            "price": price
        }
        
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        response_data = client_socket.recv(BUFFER_SIZE)
        
        if not response_data:
            print("[HATA] Server'dan yanıt alınamadı.")
            return None
        
        response = json.loads(response_data.decode('utf-8'))
        return response
    
    except Exception as e:
        print(f"[HATA] İletişim hatası: {e}")
        return None


def send_delete_request(client_socket: socket.socket, product_name: str) -> Optional[Dict[str, Any]]:
    """
    Server'a ürün silme isteği gönderir.
    """
    try:
        request_data = {
            "type": "delete_product",
            "product_name": product_name.strip()
        }
        
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        response_data = client_socket.recv(BUFFER_SIZE)
        
        if not response_data:
            print("[HATA] Server'dan yanıt alınamadı.")
            return None
        
        response = json.loads(response_data.decode('utf-8'))
        return response
    
    except Exception as e:
        print(f"[HATA] İletişim hatası: {e}")
        return None


def display_response(response: Dict[str, Any]) -> None:
    """
    Server yanıtını kullanıcıya gösterir.
    """
    print("\n" + "=" * 60)
    print("SERVER YANITI")
    print("=" * 60)
    
    if response.get("success", False):
        print(f"✓ Durum: BAŞARILI")
        print(f"  Mesaj: {response.get('message', 'N/A')}")
        
        if "product_name" in response:
            print(f"  Ürün: {response['product_name']}")
        if "quantity" in response:
            print(f"  Güncel Stok: {response['quantity']} adet")
        if "price" in response:
            print(f"  Fiyat: {response['price']:.2f} TL")
        if "category" in response:
            print(f"  Kategori: {response['category']}")
        if "status" in response:
            print(f"  Stok Durumu: {response['status']}")
        if "timestamp" in response:
            print(f"  Zaman: {response['timestamp']}")
    else:
        print(f"✗ Durum: BAŞARISIZ")
        print(f"  Hata: {response.get('message', 'Bilinmeyen hata')}")
    
    print("=" * 60 + "\n")


def get_category_choice() -> Optional[str]:
    """
    Kullanıcıdan kategori seçimi alır (sadece yetkili kategoriler).
    """
    print("\nKategori seçin:")
    for i, cat in enumerate(ALLOWED_CATEGORIES, 1):
        print(f"  {i}. {cat}")
    
    while True:
        choice = input(f"Seçiminiz (1-{len(ALLOWED_CATEGORIES)}): ").strip()
        
        if choice.lower() in ['q', 'quit', 'exit', 'çık']:
            return None
        
        try:
            choice_num = int(choice)
            if 1 <= choice_num <= len(ALLOWED_CATEGORIES):
                return ALLOWED_CATEGORIES[choice_num - 1]
            else:
                print(f"[UYARI] Geçersiz seçim. Lütfen 1-{len(ALLOWED_CATEGORIES)} arası bir sayı girin.")
        except ValueError:
            print("[UYARI] Geçerli bir sayı girin.")


def main() -> None:
    """
    Ana program döngüsü.
    """
    print("=" * 60)
    print(f"STOK YÖNETİM CLIENT UYGULAMASI - {DEPARTMENT_NAME}")
    print("=" * 60)
    print(f"Server: {SERVER_HOST}:{SERVER_PORT}")
    print(f"Yetkili Kategoriler: {', '.join(ALLOWED_CATEGORIES)}")
    print("Çıkmak için 'q' veya 'exit' yazın")
    print("=" * 60 + "\n")
    
    # Departman şifresi sor
    password = input("Departman şifresini girin: ").strip()
    
    if password != DEPARTMENT_ID:
        print(f"[HATA] Geçersiz departman şifresi!")
        print("[ÇIKIŞ] Program sonlandırılıyor...")
        return
    
    # Server'a bağlan
    client_socket = connect_to_server()
    if not client_socket:
        return
    
    try:
        # Departman kimlik doğrulaması
        if not authenticate_department(client_socket):
            client_socket.close()
            return
        
        print("\n[BAŞARILI] Server'a bağlandı. Stok işlemlerine başlayabilirsiniz.\n")
        
        # Departmanın daha önce girdiği ürünleri al
        print("[YÜKLENİYOR] Daha önce girilen ürünler kontrol ediliyor...")
        department_products = get_department_products(client_socket)
        
        if department_products:
            print(f"\n[✓ BULUNDU] {len(department_products)} adet daha önce girilmiş ürün bulundu:")
            print("-" * 60)
            for i, product in enumerate(department_products, 1):
                print(f"  {i}. {product['product_name']} - {product['category']} - {product['price']:.2f} TL")
            print("-" * 60)
            print("[BİLGİ] Stok güncelleme yaparken bu ürünlerden birini seçebilirsiniz.\n")
        else:
            print("[BİLGİ] Henüz daha önce girilmiş ürün bulunmuyor. İlk ürününüzü ekleyebilirsiniz.\n")
        
        while True:
            try:
                # İşlem seçimi
                print("\nİşlem seçin:")
                print("  1. Stok güncelle")
                print("  2. Ürün sil")
                print("  3. Güncel stokları görüntüle (yenile)")
                print("  q. Çıkış")
                
                operation = input("Seçiminiz: ").strip().lower()
                
                if operation in ['q', 'quit', 'exit', 'çık']:
                    print("\n[ÇIKIŞ] Program sonlandırılıyor...")
                    break
                
                if operation == "3":
                    # Güncel stokları görüntüle (yenile)
                    print("\n[YENİLENİYOR] Güncel stoklar alınıyor...")
                    department_products = get_department_products(client_socket)
                    
                    if department_products:
                        print(f"\n[✓ GÜNCEL] {len(department_products)} adet ürün bulundu:")
                        print("-" * 60)
                        for i, product in enumerate(department_products, 1):
                            # Mevcut stok miktarını al
                            stock = get_product_stock(client_socket, product['product_name'])
                            stock_display = f"{stock} adet" if stock is not None else "Bilinmiyor"
                            print(f"  {i}. {product['product_name']} - {product['category']} - {product['price']:.2f} TL - Stok: {stock_display}")
                        print("-" * 60)
                    else:
                        print("[BİLGİ] Henüz ürün bulunmuyor.")
                
                elif operation == "1":
                    # Stok güncelleme
                    # Önce güncel ürün listesini al
                    print("\n[YENİLENİYOR] Güncel ürün listesi alınıyor...")
                    department_products = get_department_products(client_socket)
                    
                    product_name = None
                    category_name = None
                    price = 0.0
                    current_stock = None
                    
                    # Daha önce girilmiş ürünler varsa listele
                    if department_products:
                        print("\n" + "=" * 60)
                        print("DAHA ÖNCE GİRİLEN ÜRÜNLER")
                        print("=" * 60)
                        # Önce tüm ürünlerin stok miktarlarını al
                        products_with_stock = []
                        for product in department_products:
                            stock = get_product_stock(client_socket, product['product_name'])
                            products_with_stock.append({
                                **product,
                                'stock': stock if stock is not None else 0
                            })
                        
                        for i, product in enumerate(products_with_stock, 1):
                            stock_display = f"{product['stock']} adet" if product['stock'] is not None else "Bilinmiyor"
                            print(f"  {i}. {product['product_name']}")
                            print(f"      Kategori: {product['category']} | Fiyat: {product['price']:.2f} TL | Mevcut Stok: {stock_display}")
                        print(f"\n  {len(department_products) + 1}. ➕ Yeni ürün ekle")
                        print("=" * 60)
                        
                        choice = input(f"\nÜrün seçin (1-{len(department_products) + 1}): ").strip()
                        
                        try:
                            choice_num = int(choice)
                            if 1 <= choice_num <= len(department_products):
                                # Mevcut ürün seçildi
                                selected_product = products_with_stock[choice_num - 1]
                                product_name = selected_product['product_name']
                                category_name = selected_product['category']
                                price = selected_product['price']
                                current_stock = selected_product['stock']
                                print(f"\n[SEÇİLEN ÜRÜN] {product_name}")
                                print(f"  Kategori: {category_name}")
                                print(f"  Fiyat: {price:.2f} TL")
                                if current_stock is not None:
                                    print(f"  Mevcut Stok: {current_stock} adet")
                                else:
                                    print(f"  Mevcut Stok: Bilinmiyor")
                            elif choice_num == len(department_products) + 1:
                                # Yeni ürün
                                product_name = input("Ürün adı girin: ").strip()
                                if not product_name:
                                    print("[UYARI] Ürün adı boş olamaz.\n")
                                    continue
                                category_name = get_category_choice()
                                if category_name is None:
                                    continue
                                price_str = input("Ürün fiyatı girin (örn: 3500TL veya 3500): ").strip()
                                if not price_str:
                                    price_str = "0"
                                try:
                                    price_clean = price_str.strip().upper()
                                    price_clean = price_clean.replace('TL', '').replace('₺', '').replace(',', '.').strip()
                                    price = float(price_clean) if price_clean else 0.0
                                except ValueError:
                                    print("[HATA] Geçersiz fiyat formatı. 0 olarak ayarlandı.")
                                    price = 0.0
                            else:
                                print("[UYARI] Geçersiz seçim.\n")
                                continue
                        except ValueError:
                            # Sayı değilse, ürün adı olarak kabul et
                            product_name = choice.strip()
                            if not product_name:
                                print("[UYARI] Ürün adı boş olamaz.\n")
                                continue
                            category_name = get_category_choice()
                            if category_name is None:
                                continue
                            price_str = input("Ürün fiyatı girin (örn: 3500TL veya 3500): ").strip()
                            if not price_str:
                                price_str = "0"
                            try:
                                price_clean = price_str.strip().upper()
                                price_clean = price_clean.replace('TL', '').replace('₺', '').replace(',', '.').strip()
                                price = float(price_clean) if price_clean else 0.0
                            except ValueError:
                                print("[HATA] Geçersiz fiyat formatı. 0 olarak ayarlandı.")
                                price = 0.0
                    else:
                        # Daha önce girilmiş ürün yok, normal akış
                        product_name = input("Ürün adı girin: ").strip()
                        
                        if not product_name:
                            print("[UYARI] Ürün adı boş olamaz.\n")
                            continue
                        
                        # Mevcut stok miktarını kontrol et
                        current_stock = get_product_stock(client_socket, product_name)
                        if current_stock is not None:
                            print(f"[BİLGİ] Bu ürünün mevcut stoku: {current_stock} adet")
                        
                        category_name = get_category_choice()
                        if category_name is None:
                            continue
                        
                        price_str = input("Ürün fiyatı girin (örn: 3500TL veya 3500): ").strip()
                        if not price_str:
                            price_str = "0"
                        try:
                            price_clean = price_str.strip().upper()
                            price_clean = price_clean.replace('TL', '').replace('₺', '').replace(',', '.').strip()
                            price = float(price_clean) if price_clean else 0.0
                        except ValueError:
                            print("[HATA] Geçersiz fiyat formatı. 0 olarak ayarlandı.")
                            price = 0.0
                    
                    # Stok güncelleme seçeneği
                    quantity = None
                    if current_stock is not None:
                        print(f"\n[Mevcut Stok: {current_stock} adet]")
                        print("Stok güncelleme seçeneği:")
                        print("  1. Yeni stok miktarı gir (mevcut stok yerine geçer)")
                        print("  2. Stok ekle (mevcut stoka eklenir)")
                        print("  3. Stok azalt (mevcut stoktan çıkarılır)")
                        
                        stock_option = input("Seçiminiz (1-3): ").strip()
                        
                        if stock_option == "2":
                            # Stok ekle
                            add_str = input("Eklenecek stok miktarını girin: ").strip()
                            if not add_str:
                                print("[UYARI] Miktar boş olamaz.\n")
                                continue
                            try:
                                add_amount = int(add_str)
                                if add_amount < 0:
                                    print("[UYARI] Pozitif bir değer girin.\n")
                                    continue
                                quantity = current_stock + add_amount
                                print(f"[BİLGİ] {add_amount} adet eklenecek. Yeni stok: {quantity} adet")
                            except ValueError:
                                print("[HATA] Geçerli bir sayı girin.\n")
                                continue
                        elif stock_option == "3":
                            # Stok azalt
                            subtract_str = input("Azaltılacak stok miktarını girin: ").strip()
                            if not subtract_str:
                                print("[UYARI] Miktar boş olamaz.\n")
                                continue
                            try:
                                subtract_amount = int(subtract_str)
                                if subtract_amount < 0:
                                    print("[UYARI] Pozitif bir değer girin.\n")
                                    continue
                                if subtract_amount > current_stock:
                                    print(f"[UYARI] Mevcut stoktan ({current_stock}) fazla azaltılamaz.\n")
                                    continue
                                quantity = current_stock - subtract_amount
                                print(f"[BİLGİ] {subtract_amount} adet azaltılacak. Yeni stok: {quantity} adet")
                            except ValueError:
                                print("[HATA] Geçerli bir sayı girin.\n")
                                continue
                        elif stock_option == "1":
                            # Yeni stok miktarı
                            quantity_str = input("Yeni stok miktarını girin: ").strip()
                            if not quantity_str:
                                print("[UYARI] Stok miktarı boş olamaz.\n")
                                continue
                            
                            is_valid, quantity, price_validated, error_message = validate_input(product_name, quantity_str, str(price), category_name)
                            
                            if not is_valid:
                                print(f"[HATA] {error_message}\n")
                                continue
                        else:
                            print("[UYARI] Geçersiz seçim. Varsayılan olarak yeni stok miktarı girilecek.\n")
                            quantity_str = input("Yeni stok miktarını girin: ").strip()
                            if not quantity_str:
                                print("[UYARI] Stok miktarı boş olamaz.\n")
                                continue
                            
                            is_valid, quantity, price_validated, error_message = validate_input(product_name, quantity_str, str(price), category_name)
                            
                            if not is_valid:
                                print(f"[HATA] {error_message}\n")
                                continue
                    else:
                        # Mevcut stok bilinmiyor, normal akış
                        quantity_str = input("Stok miktarı girin: ").strip()
                        if not quantity_str:
                            print("[UYARI] Stok miktarı boş olamaz.\n")
                            continue
                        
                        is_valid, quantity, price_validated, error_message = validate_input(product_name, quantity_str, str(price), category_name)
                        
                        if not is_valid:
                            print(f"[HATA] {error_message}\n")
                            continue
                    
                    # Fiyat doğrulamadan geçtiyse onu kullan
                    if price_validated is not None:
                        price = price_validated
                    
                    print(f"\n[GÖNDERİLİYOR] {product_name} -> {quantity} adet, {price:.2f} TL, Kategori: {category_name}...")
                    response = send_stock_update(client_socket, product_name, quantity, category_name, price)
                    
                    if response:
                        display_response(response)
                        # Ürün listesini güncelle (yeni ürün eklendiyse veya mevcut ürün güncellendiyse)
                        print("\n[GÜNCELLENİYOR] Ürün listesi yenileniyor...")
                        department_products = get_department_products(client_socket)
                        if department_products:
                            print(f"[✓ GÜNCELLENDİ] {len(department_products)} adet ürün listede.")
                        else:
                            print("[BİLGİ] Ürün listesi boş.")
                    else:
                        print("[HATA] Server ile iletişim kurulamadı.\n")
                
                elif operation == "2":
                    # Ürün silme
                    # Önce güncel ürün listesini al
                    print("\n[YENİLENİYOR] Güncel ürün listesi alınıyor...")
                    department_products = get_department_products(client_socket)
                    
                    if department_products:
                        print(f"\n[GÜNCEL ÜRÜNLER] {len(department_products)} adet ürün:")
                        print("-" * 60)
                        for i, product in enumerate(department_products, 1):
                            print(f"  {i}. {product['product_name']} - {product['category']} - {product['price']:.2f} TL")
                        print("-" * 60)
                    
                    product_name = input("\nSilinecek ürün adını girin: ").strip()
                    
                    if not product_name:
                        print("[UYARI] Ürün adı boş olamaz.\n")
                        continue
                    
                    confirm = input(f"'{product_name}' ürününü silmek istediğinizden emin misiniz? (e/h): ").strip().lower()
                    
                    if confirm not in ['e', 'evet', 'y', 'yes']:
                        print("[İPTAL] Silme işlemi iptal edildi.\n")
                        continue
                    
                    print(f"\n[SİLİNİYOR] {product_name}...")
                    response = send_delete_request(client_socket, product_name)
                    
                    if response:
                        display_response(response)
                    else:
                        print("[HATA] Server ile iletişim kurulamadı.\n")
                
                else:
                    print("[UYARI] Geçersiz seçim. Lütfen 1, 2 veya q girin.\n")
            
            except KeyboardInterrupt:
                print("\n\n[ÇIKIŞ] Ctrl+C ile program sonlandırıldı.")
                break
            except EOFError:
                print("\n\n[ÇIKIŞ] Giriş akışı sonlandı.")
                break
            except Exception as e:
                print(f"\n[BEKLENMEYEN HATA] {e}\n")
    
    finally:
        client_socket.close()
        print("[KAPANDI] Client uygulaması kapatıldı.")


if __name__ == "__main__":
    main()






