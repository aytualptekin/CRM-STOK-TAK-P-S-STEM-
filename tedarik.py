"""
tedarik.py
Kritik ve stoğu bitmiş ürünleri tedarik sistemine bildiren client uygulaması
Server'dan gerçek zamanlı kritik stok bildirimlerini alır
"""

import socket
import json
import time
import database
from typing import List, Tuple, Dict, Any
from datetime import datetime


# Server ayarları
SERVER_HOST = "localhost"
SERVER_PORT = 8888
BUFFER_SIZE = 4096

# Kontrol aralığı (saniye) - periyodik kontrol için
CHECK_INTERVAL = 60  # 60 saniyede bir kontrol et

# Kritik stok eşiği
CRITICAL_THRESHOLD = 10


def analyze_stock_status(quantity: int) -> str:
    """
    Stok miktarına göre durum analizi yapar.
    
    Args:
        quantity (int): Stok miktarı
        
    Returns:
        str: Durum mesajı ("KRİTİK", "AZALIYOR", "NORMAL")
    """
    if quantity == 0:
        return "KRİTİK (STOK TÜKENMİŞ)"
    elif quantity < 10:
        return "KRİTİK"
    elif quantity < 30:
        return "AZALIYOR"
    else:
        return "NORMAL"


def get_critical_products() -> List[Tuple[str, int, str, float]]:
    """
    Kritik ve stoğu bitmiş ürünleri veritabanından getirir.
    
    Returns:
        List[Tuple]: (ürün_adı, stok_miktarı, kategori, fiyat) listesi
    """
    all_stock = database.get_all_stock()
    critical_products = []
    
    for product_name, quantity, category_name, price in all_stock:
        if quantity <= CRITICAL_THRESHOLD:
            critical_products.append((product_name, quantity, category_name, price))
    
    return critical_products


def send_notification_to_supply_system(notification: Dict[str, Any]) -> None:
    """
    Tedarik sistemine bildirim gösterir (server'dan gelen bildirimleri işler).
    
    Args:
        notification (Dict): Server'dan gelen bildirim verisi
    """
    product_name = notification.get("product_name", "Bilinmeyen")
    quantity = notification.get("quantity", 0)
    category_name = notification.get("category", "Bilinmeyen")
    price = notification.get("price", 0.0)
    status = notification.get("status", "Bilinmeyen")
    timestamp = notification.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    urgency_message = notification.get("urgency", "KRİTİK STOK UYARISI")
    message = notification.get("message", "")
    
    # Stok 5'in altındaysa özel mesaj
    if quantity < 5:
        special_message = f"{product_name} TÜKENMEK ÜZERE (STOK SAYISI: {quantity}) ACİL TEDARİK EDİLMESİ LAZIM"
    else:
        special_message = message
    
    # Konsola acil uyarı yazdır
    print("\n" + "!" * 80)
    print("!" * 80)
    print(f"!!! {urgency_message} !!!")
    print("!" * 80)
    print("TEDARİK SİSTEMİNE BİLDİRİM ALINDI (SERVER'DAN)")
    print("=" * 80)
    print(f"Ürün Adı: {product_name}")
    print(f"Kategori: {category_name}")
    print(f"Mevcut Stok: {quantity} adet")
    print(f"Fiyat: {price:.2f} TL")
    print(f"Durum: {status}")
    print(f"Zaman: {timestamp}")
    if quantity < 5:
        print("=" * 80)
        print("⚠️  " + "=" * 76 + "  ⚠️")
        print(f"⚠️  {special_message}  ⚠️")
        print("⚠️  " + "=" * 76 + "  ⚠️")
        print("=" * 80)
    else:
        print(f"Mesaj: {message}")
    print("=" * 80)
    print("!" * 80)
    print("!" * 80 + "\n")
    
    # JSON formatında bildirim
    notification_json = json.dumps(notification, ensure_ascii=False, indent=2)
    print("[BİLDİRİM DETAYI]")
    print(notification_json)
    print()


def check_and_notify() -> None:
    """
    Kritik ürünleri kontrol eder ve bildirim gönderir (periyodik kontrol için).
    """
    try:
        critical_products = get_critical_products()
        
        if not critical_products:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Kritik stok bulunamadı. Tüm ürünler normal seviyede.")
            return
        
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {len(critical_products)} kritik ürün tespit edildi (Periyodik kontrol)!")
        
        for product_name, quantity, category_name, price in critical_products:
            status = analyze_stock_status(quantity)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            if quantity == 0:
                urgency_message = "ACİL STOK YENİLE - STOK TÜKENMİŞ"
                message = f"{product_name} TÜKENMEK ÜZERE (STOK SAYISI: {quantity}) ACİL TEDARİK EDİLMESİ LAZIM"
            elif quantity < 5:
                urgency_message = "ACİL STOK YENİLE - TÜKENMEK ÜZERE"
                message = f"{product_name} TÜKENMEK ÜZERE (STOK SAYISI: {quantity}) ACİL TEDARİK EDİLMESİ LAZIM"
            elif quantity <= 10:
                urgency_message = "ACİL STOK YENİLE"
                message = f"{urgency_message}: {product_name} - Mevcut stok: {quantity} adet - Durum: {status}"
            else:
                urgency_message = "KRİTİK STOK UYARISI"
                message = f"{urgency_message}: {product_name} - Mevcut stok: {quantity} adet - Durum: {status}"
            
            notification = {
                "type": "supply_notification",
                "urgency": urgency_message,
                "product_name": product_name,
                "quantity": quantity,
                "category": category_name,
                "price": price,
                "status": status,
                "timestamp": timestamp,
                "message": message
            }
            
            send_notification_to_supply_system(notification)
            time.sleep(0.5)  # Bildirimler arasında kısa bir bekleme
    
    except Exception as e:
        print(f"[HATA] Kontrol sırasında hata oluştu: {e}")


def connect_to_server() -> socket.socket:
    """
    Server'a bağlantı kurar.
    
    Returns:
        socket.socket: Bağlantı socket'i
    """
    while True:
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.settimeout(30)  # 30 saniye timeout
            client_socket.connect((SERVER_HOST, SERVER_PORT))
            print(f"[BAĞLANTI] Server'a bağlandı: {SERVER_HOST}:{SERVER_PORT}")
            return client_socket
        except socket.timeout:
            print("[HATA] Server'a bağlanırken zaman aşımı oluştu. Tekrar deneniyor...")
            time.sleep(5)
        except ConnectionRefusedError:
            print(f"[HATA] Server'a bağlanılamadı. ({SERVER_HOST}:{SERVER_PORT})")
            print("[İPUCU] Server'ın çalıştığından emin olun: python server.py")
            print("[BEKLEME] 5 saniye sonra tekrar deneniyor...")
            time.sleep(5)
        except Exception as e:
            print(f"[HATA] Bağlantı hatası: {e}")
            print("[BEKLEME] 5 saniye sonra tekrar deneniyor...")
            time.sleep(5)


def register_as_supply_client(client_socket: socket.socket) -> bool:
    """
    Server'a tedarik sistemi olarak kayıt olur.
    
    Args:
        client_socket (socket.socket): Server socket bağlantısı
        
    Returns:
        bool: Başarılı ise True
    """
    try:
        request_data = {
            "type": "register_supply_client"
        }
        
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        response_data = client_socket.recv(BUFFER_SIZE)
        
        if not response_data:
            print("[HATA] Server'dan yanıt alınamadı.")
            return False
        
        response = json.loads(response_data.decode('utf-8'))
        
        if response.get("success", False):
            print("[BAŞARILI] Tedarik sistemi olarak server'a kaydedildi.")
            return True
        else:
            print(f"[HATA] Kayıt başarısız: {response.get('message', 'Bilinmeyen hata')}")
            return False
    
    except Exception as e:
        print(f"[HATA] Kayıt hatası: {e}")
        return False


def listen_for_notifications(client_socket: socket.socket) -> None:
    """
    Server'dan gelen bildirimleri dinler.
    
    Args:
        client_socket (socket.socket): Server socket bağlantısı
    """
    try:
        while True:
            # Server'dan veri al
            data = client_socket.recv(BUFFER_SIZE)
            
            if not data:
                print("[UYARI] Server bağlantısı koptu. Yeniden bağlanılıyor...")
                break
            
            try:
                notification = json.loads(data.decode('utf-8'))
                
                # Kritik stok bildirimi kontrolü
                if notification.get("type") == "urgent_supply_notification":
                    send_notification_to_supply_system(notification)
                else:
                    # Diğer mesaj tipleri için
                    print(f"[BİLDİRİM] Server'dan mesaj alındı: {notification.get('type', 'bilinmeyen')}")
            
            except json.JSONDecodeError as e:
                print(f"[HATA] Geçersiz JSON formatı: {e}")
            except Exception as e:
                print(f"[HATA] Bildirim işlenirken hata: {e}")
    
    except socket.timeout:
        print("[UYARI] Server yanıtı zaman aşımına uğradı.")
    except Exception as e:
        print(f"[HATA] Bildirim dinleme hatası: {e}")


def main() -> None:
    """
    Ana program döngüsü - server'a bağlanır ve bildirimleri dinler.
    """
    print("=" * 80)
    print("TEDARİK BİLDİRİM SİSTEMİ")
    print("=" * 80)
    print(f"Server: {SERVER_HOST}:{SERVER_PORT}")
    print(f"Kritik Stok Eşiği: {CRITICAL_THRESHOLD} adet")
    print("Durdurmak için Ctrl+C tuşlarına basın")
    print("=" * 80 + "\n")
    
    # Veritabanını başlat
    try:
        database.init_db()
        print("[BAŞLATILDI] Veritabanı bağlantısı kuruldu.\n")
    except Exception as e:
        print(f"[HATA] Veritabanı başlatılamadı: {e}")
        return
    
    # İlk kontrolü hemen yap
    print("[İLK KONTROL] Kritik ürünler kontrol ediliyor...\n")
    check_and_notify()
    
    # Periyodik kontrol için thread (opsiyonel)
    import threading
    
    def periodic_check():
        while True:
            time.sleep(CHECK_INTERVAL)
            check_and_notify()
    
    periodic_thread = threading.Thread(target=periodic_check, daemon=True)
    periodic_thread.start()
    
    # Server'a bağlan ve bildirimleri dinle
    while True:
        try:
            client_socket = connect_to_server()
            
            # Tedarik sistemi olarak kayıt ol
            if not register_as_supply_client(client_socket):
                client_socket.close()
                time.sleep(5)
                continue
            
            print("\n[BİLDİRİM DİNLEME] Server'dan kritik stok bildirimleri dinleniyor...\n")
            
            # Bildirimleri dinle
            listen_for_notifications(client_socket)
            
            # Bağlantı koptu, yeniden bağlan
            client_socket.close()
            print("[YENİDEN BAĞLANIYOR] 5 saniye sonra tekrar bağlanılacak...\n")
            time.sleep(5)
        
        except KeyboardInterrupt:
            print("\n\n[ÇIKIŞ] Program sonlandırılıyor...")
            try:
                client_socket.close()
            except:
                pass
            print("[KAPANDI] Tedarik bildirim sistemi kapatıldı.")
            break
        except Exception as e:
            print(f"[HATA] Beklenmeyen hata: {e}")
            print("[YENİDEN BAĞLANIYOR] 5 saniye sonra tekrar bağlanılacak...\n")
            time.sleep(5)


if __name__ == "__main__":
    main()
