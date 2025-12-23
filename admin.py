"""
admin.py
Admin paneli - Tüm stokları görüntüleme ve yönetme
Admin şifresi: admin
"""

import socket
import json
import sys
from typing import Optional, Dict, Any, List
import database

# Server ayarları
SERVER_HOST = "localhost"
SERVER_PORT = 8888
BUFFER_SIZE = 4096
ADMIN_PASSWORD = "admin"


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


def get_all_stock() -> List[tuple]:
    """
    Tüm stokları veritabanından alır.
    """
    return database.get_all_stock()


def display_all_stock() -> None:
    """
    Tüm stokları tablo halinde gösterir.
    """
    stock_list = get_all_stock()
    
    if not stock_list:
        print("\n[UYARI] Henüz hiç ürün bulunmuyor.")
        return
    
    print("\n" + "=" * 80)
    print("TÜM STOKLAR")
    print("=" * 80)
    print(f"{'ÜRÜN ADI':<30} {'KATEGORİ':<20} {'STOK':<10} {'FİYAT':<15} {'DURUM':<20}")
    print("-" * 80)
    
    for product_name, quantity, category_name, price in stock_list:
        status = analyze_stock_status(quantity)
        print(f"{product_name[:28]:<30} {category_name[:18]:<20} {str(quantity):<10} {price:.2f} TL{'':<6} {status:<20}")
    
    print("=" * 80)
    print(f"\nToplam {len(stock_list)} ürün bulundu.\n")


def analyze_stock_status(quantity: int) -> str:
    """
    Stok miktarına göre durum analizi yapar.
    """
    if quantity == 0:
        return "KRİTİK (STOK TÜKENMİŞ)"
    elif quantity < 10:
        return "KRİTİK"
    elif quantity < 30:
        return "AZALIYOR"
    else:
        return "NORMAL"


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


def get_all_categories() -> List[str]:
    """
    Tüm kategorileri getirir.
    """
    return database.get_all_categories()


def main() -> None:
    """
    Ana program döngüsü.
    """
    print("=" * 60)
    print("ADMİN PANELİ - STOK YÖNETİM SİSTEMİ")
    print("=" * 60)
    print(f"Server: {SERVER_HOST}:{SERVER_PORT}")
    print("Çıkmak için 'q' veya 'exit' yazın")
    print("=" * 60 + "\n")
    
    # Admin şifresi sor
    password = input("Admin şifresini girin: ").strip()
    
    if password != ADMIN_PASSWORD:
        print(f"[HATA] Geçersiz admin şifresi!")
        print("[ÇIKIŞ] Program sonlandırılıyor...")
        return
    
    # Veritabanını başlat
    try:
        database.init_db()
    except Exception as e:
        print(f"[HATA] Veritabanı başlatılamadı: {e}")
        return
    
    # Server'a bağlan
    client_socket = connect_to_server()
    if not client_socket:
        return
    
    try:
        print("\n[BAŞARILI] Admin paneline giriş yapıldı.\n")
        
        while True:
            try:
                # İşlem seçimi
                print("\nİşlem seçin:")
                print("  1. Tüm stokları görüntüle")
                print("  2. Stok güncelle")
                print("  3. Ürün sil")
                print("  q. Çıkış")
                
                operation = input("Seçiminiz: ").strip().lower()
                
                if operation in ['q', 'quit', 'exit', 'çık']:
                    print("\n[ÇIKIŞ] Program sonlandırılıyor...")
                    break
                
                if operation == "1":
                    # Tüm stokları göster
                    display_all_stock()
                
                elif operation == "2":
                    # Stok güncelleme
                    display_all_stock()
                    
                    product_name = input("\nGüncellenecek ürün adını girin: ").strip()
                    
                    if not product_name:
                        print("[UYARI] Ürün adı boş olamaz.\n")
                        continue
                    
                    # Mevcut ürün bilgilerini al
                    product_info = database.get_product_info(product_name)
                    if product_info:
                        current_stock, current_category, current_price = product_info
                        print(f"\n[Mevcut Bilgiler]")
                        print(f"  Ürün: {product_name}")
                        print(f"  Kategori: {current_category}")
                        print(f"  Stok: {current_stock} adet")
                        print(f"  Fiyat: {current_price:.2f} TL")
                    else:
                        print(f"\n[YENİ ÜRÜN] '{product_name}' için yeni kayıt oluşturulacak.")
                        current_category = "Genel"
                        current_price = 0.0
                    
                    # Kategori seçimi
                    categories = get_all_categories()
                    if categories:
                        print("\nKategoriler:")
                        for i, cat in enumerate(categories, 1):
                            print(f"  {i}. {cat}")
                        print(f"  {len(categories) + 1}. Yeni kategori gir")
                        
                        cat_choice = input(f"Kategori seçin (1-{len(categories) + 1}): ").strip()
                        try:
                            cat_num = int(cat_choice)
                            if 1 <= cat_num <= len(categories):
                                category_name = categories[cat_num - 1]
                            elif cat_num == len(categories) + 1:
                                category_name = input("Yeni kategori adı girin: ").strip()
                                if not category_name:
                                    category_name = "Genel"
                            else:
                                print("[UYARI] Geçersiz seçim. Mevcut kategori kullanılacak.")
                                category_name = current_category if product_info else "Genel"
                        except ValueError:
                            category_name = cat_choice.strip() if cat_choice.strip() else (current_category if product_info else "Genel")
                    else:
                        category_name = input("Kategori adı girin (boş bırakırsanız 'Genel'): ").strip()
                        if not category_name:
                            category_name = "Genel"
                    
                    # Stok miktarı
                    quantity_str = input("Yeni stok miktarını girin: ").strip()
                    if not quantity_str:
                        print("[UYARI] Stok miktarı boş olamaz.\n")
                        continue
                    
                    try:
                        quantity = int(quantity_str)
                        if quantity < 0:
                            print("[HATA] Stok miktarı negatif olamaz.\n")
                            continue
                    except ValueError:
                        print("[HATA] Geçerli bir sayı girin.\n")
                        continue
                    
                    # Fiyat
                    price_str = input("Ürün fiyatı girin (örn: 3500TL veya 3500, boş bırakırsanız mevcut fiyat): ").strip()
                    if not price_str:
                        price = current_price if product_info else 0.0
                    else:
                        try:
                            price_clean = price_str.strip().upper()
                            price_clean = price_clean.replace('TL', '').replace('₺', '').replace(',', '.').strip()
                            price = float(price_clean) if price_clean else 0.0
                        except ValueError:
                            print("[HATA] Geçersiz fiyat formatı. Mevcut fiyat kullanılacak.")
                            price = current_price if product_info else 0.0
                    
                    print(f"\n[GÖNDERİLİYOR] {product_name} -> {quantity} adet, {price:.2f} TL, Kategori: {category_name}...")
                    response = send_stock_update(client_socket, product_name, quantity, category_name, price)
                    
                    if response:
                        display_response(response)
                    else:
                        print("[HATA] Server ile iletişim kurulamadı.\n")
                
                elif operation == "3":
                    # Ürün silme
                    display_all_stock()
                    
                    product_name = input("\nSilinecek ürün adını girin: ").strip()
                    
                    if not product_name:
                        print("[UYARI] Ürün adı boş olamaz.\n")
                        continue
                    
                    confirm = input(f"'{product_name}' ürününü silmek istediğinizden emin misiniz? (e/h): ").strip().lower()
                    
                    if confirm not in ['e', 'evet', 'y', 'yes']:
                        print("[İPTAL] Silme işlemi iptal edildi.\n")
                        continue
                    
                    success = database.delete_product(product_name)
                    
                    if success:
                        print(f"\n[BAŞARILI] '{product_name}' ürünü silindi.\n")
                    else:
                        print(f"\n[HATA] '{product_name}' ürünü bulunamadı veya silinemedi.\n")
                
                else:
                    print("[UYARI] Geçersiz seçim. Lütfen 1, 2, 3 veya q girin.\n")
            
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
        print("[KAPANDI] Admin paneli kapatıldı.")


if __name__ == "__main__":
    main()



