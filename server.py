"""
server.py
Socket tabanlı stok yönetim sunucusu

Bu sunucu;
- Terminal client'larından (`client.py`, `client1.py`, `client2.py`)
- Web arayüzünden (`web_server.py`)
- Tedarik bildirim sisteminden (`tedarik.py`)
gelen istekleri dinler ve `database.py` üzerinden SQLite veritabanını günceller.
"""

import socket
import threading
import json
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional

import database


# Socket server ayarları (tüm client dosyaları ile uyumlu olmalı)
HOST = "localhost"
PORT = 8888
BUFFER_SIZE = 4096
MAX_CLIENTS = 50

# Aktif client sayacı (sadece bilgi amaçlı)
active_clients_lock = threading.Lock()
active_clients = 0

# Tedarik client'larını (kritik stok bildirimleri için) tutan liste
SUPPLY_CLIENTS: List[socket.socket] = []
SUPPLY_CLIENTS_LOCK = threading.Lock()


def analyze_stock_status(quantity: int) -> str:
    """
    Stok miktarına göre durum analizi yapar.
    README dokümantasyonu ile uyumlu seviyeler döner.
    """
    if quantity == 0:
        return "KRİTİK (STOK TÜKENMİŞ)"
    elif quantity < 10:
        return "KRİTİK"
    elif quantity < 30:
        return "AZALIYOR"
    else:
        return "NORMAL"


def print_stock_table() -> None:
    """
    Tüm stokları tablo halinde konsola yazdırır (README'deki örneğe benzer).
    """
    stock_list = database.get_all_stock()

    print("\n" + "=" * 60)
    print("STOK DURUMU TABLOSU")
    print("=" * 60)
    print("ÜRÜN ADI".ljust(30) + "MİKTAR".ljust(10) + "DURUM".ljust(20))
    print("-" * 60)

    for product_name, quantity, category_name, price in stock_list:
        status = analyze_stock_status(quantity)
        print(
            f"{product_name[:28].ljust(30)}"
            f"{str(quantity).ljust(10)}"
            f"{status.ljust(20)}"
        )

    print("=" * 60 + "\n")


def register_supply_client(conn: socket.socket) -> Dict[str, Any]:
    """
    Tedarik sistemi client'ını kaydeder (tedarik.py).
    """
    with SUPPLY_CLIENTS_LOCK:
        if conn not in SUPPLY_CLIENTS:
            SUPPLY_CLIENTS.append(conn)

    print("[BİLGİ] Yeni tedarik client'ı kaydedildi.")
    return {"success": True, "message": "Tedarik client'ı olarak kayıt başarılı"}


def forward_supply_notification(notification: Dict[str, Any]) -> Dict[str, Any]:
    """
    Web arayüzünden gelen acil tedarik uyarılarını
    tüm kayıtlı tedarik client'larına iletir.
    """
    disconnected: List[socket.socket] = []

    with SUPPLY_CLIENTS_LOCK:
        for client in SUPPLY_CLIENTS:
            try:
                client.send(json.dumps(notification, ensure_ascii=False).encode("utf-8"))
            except Exception:
                # Bağlantısı kopmuş client'ları daha sonra listeden çıkar
                disconnected.append(client)

        for client in disconnected:
            try:
                SUPPLY_CLIENTS.remove(client)
            except ValueError:
                pass

    if disconnected:
        print(
            f"[UYARI] {len(disconnected)} tedarik client'ı bağlantısı koptu, listeden çıkarıldı."
        )

    print("[BİLDİRİM] Kritik stok bildirimi tedarik sistemine iletildi.")
    return {"success": True, "message": "Bildirim tedarik client'larına iletildi"}


def handle_department_auth(
    addr: Tuple[str, int], data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Departman bazlı client'lar için kimlik doğrulama.
    client1.py: departman_id = 11
    client2.py: departman_id = 22
    """
    department_id = str(data.get("department_id", "")).strip()

    if department_id == "11":
        allowed_categories = ["Bilgisayar", "Elektronik", "Genel"]
        dept_name = "Departman 1"
    elif department_id == "22":
        allowed_categories = ["Kırtasiye", "Mobilya", "Genel"]
        dept_name = "Departman 2"
    else:
        print(f"[YETKİ HATASI] {addr} için geçersiz departman id: {department_id}")
        return {"success": False, "message": "Geçersiz departman kimliği"}

    print(
        f"[GİRİŞ] {addr} -> {dept_name} (ID: {department_id}) olarak kimlik doğrulandı."
    )
    return {
        "success": True,
        "message": "Departman girişi başarılı",
        "allowed_categories": allowed_categories,
    }


def handle_get_department_products(
    data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Departmanın daha önce girdiği ürünleri döner.
    """
    department_id = str(data.get("department_id", "")).strip()
    if not department_id:
        return {"success": False, "message": "Departman bilgisi eksik"}

    products = database.get_department_products(department_id)
    products_list = [
        {
            "product_name": name,
            "category": category,
            "price": price,
        }
        for name, category, price in products
    ]

    return {"success": True, "products": products_list}


def handle_delete_product(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ürünü veritabanından siler.
    """
    product_name = str(data.get("product_name", "")).strip()
    if not product_name:
        return {"success": False, "message": "Ürün adı boş olamaz"}

    success = database.delete_product(product_name)
    if success:
        print(f"[SİLME] Ürün silindi: {product_name}")
        return {
            "success": True,
            "message": f"Ürün silindi: {product_name}",
            "product_name": product_name,
        }
    else:
        return {"success": False, "message": "Ürün bulunamadı veya silinemedi"}


def handle_get_stock(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Belirli bir ürünün stok miktarını döner.
    """
    product_name = str(data.get("product_name", "")).strip()
    if not product_name:
        return {"success": False, "message": "Ürün adı boş olamaz"}

    quantity = database.get_stock(product_name)
    if quantity is not None:
        return {
            "success": True,
            "quantity": quantity,
            "product_name": product_name
        }
    else:
        return {"success": False, "message": "Ürün bulunamadı"}


def handle_stock_update(
    addr: Tuple[str, int],
    data: Dict[str, Any],
    department_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    client.py, client1.py, client2.py ve web_server.py'den gelen
    stok güncelleme isteklerini işler.
    """
    product_name = str(data.get("product_name", "")).strip()
    quantity = data.get("quantity", None)
    category_name = str(data.get("category_name", "Genel")).strip() or "Genel"
    price = data.get("price", 0.0)

    if not product_name:
        return {"success": False, "message": "Ürün adı boş olamaz"}

    try:
        quantity_int = int(quantity)
    except (TypeError, ValueError):
        return {"success": False, "message": "Geçersiz stok miktarı"}

    try:
        price_float = float(price)
    except (TypeError, ValueError):
        price_float = 0.0

    if quantity_int < 0:
        return {"success": False, "message": "Stok miktarı negatif olamaz"}

    # Veritabanında güncelle
    success = database.update_stock(
        product_name, quantity_int, category_name, price_float
    )
    if not success:
        return {"success": False, "message": "Stok güncellenemedi"}

    status = analyze_stock_status(quantity_int)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print("\n[GÜNCELLEME] {} tarafından:".format(f"{addr[0]}:{addr[1]}"))
    print(f"  Ürün: {product_name}")
    print(f"  Miktar: {quantity_int}")
    print(f"  Kategori: {category_name}")
    print(f"  Fiyat: {price_float:.2f} TL")
    print(f"  Durum: {status}")

    # Departman client'ları için, hangi departmanın girdiğini kaydet
    if department_id:
        database.save_department_product(
            department_id, product_name, category_name, price_float
        )

    # Güncel tabloyu yazdır
    print_stock_table()

    return {
        "success": True,
        "message": f"Stok güncellendi: {product_name} = {quantity_int} adet",
        "product_name": product_name,
        "quantity": quantity_int,
        "category": category_name,
        "price": price_float,
        "status": status,
        "timestamp": timestamp,
    }


def handle_client(conn: socket.socket, addr: Tuple[str, int]) -> None:
    """
    Her client bağlantısı için ayrı thread içinde çalışan fonksiyon.
    """
    global active_clients
    print(f"[YENİ BAĞLANTI] {addr[0]}:{addr[1]} bağlandı")

    with active_clients_lock:
        active_clients += 1
        print(f"[AKTİF CLIENT SAYISI] {active_clients}")

    conn_department_id: Optional[str] = None

    try:
        while True:
            data = conn.recv(BUFFER_SIZE)
            if not data:
                break

            try:
                message = data.decode("utf-8")
                request = json.loads(message)
            except Exception as e:
                print(f"[HATA] Geçersiz veri {addr}: {e}")
                response = {
                    "success": False,
                    "message": "Geçersiz JSON verisi",
                }
                conn.send(json.dumps(response, ensure_ascii=False).encode("utf-8"))
                continue

            msg_type = request.get("type")

            # Tip bazlı istekler
            if msg_type == "department_auth":
                resp = handle_department_auth(addr, request)
                if resp.get("success"):
                    # Bu bağlantı için departman id'sini sakla
                    conn_department_id = str(request.get("department_id"))

            elif msg_type == "get_department_products":
                # Bu bağlantı için önceden kaydedilmiş departman id'sini kullan
                if not conn_department_id:
                    resp = {
                        "success": False,
                        "message": "Önce departman girişi yapılmalıdır",
                    }
                else:
                    resp = handle_get_department_products(
                        {"department_id": conn_department_id}
                    )

            elif msg_type == "delete_product":
                resp = handle_delete_product(request)

            elif msg_type == "get_stock":
                resp = handle_get_stock(request)

            elif msg_type == "register_supply_client":
                resp = register_supply_client(conn)

            elif msg_type == "forward_supply_notification":
                # web_server.py'den gelen kritik stok bildirimi
                notification = request.get("notification", {})
                if not isinstance(notification, dict):
                    resp = {
                        "success": False,
                        "message": "Geçersiz bildirim verisi",
                    }
                else:
                    resp = forward_supply_notification(notification)

            else:
                # Tip belirtilmemişse veya tanınmıyorsa,
                # bunu stok güncelleme isteği olarak yorumla
                resp = handle_stock_update(
                    addr, request, department_id=conn_department_id
                )

            try:
                conn.send(json.dumps(resp, ensure_ascii=False).encode("utf-8"))
            except Exception as e:
                print(f"[HATA] Yanıt gönderilemedi {addr}: {e}")
                break

    finally:
        conn.close()
        with active_clients_lock:
            active_clients -= 1
            print(
                f"[BAĞLANTI KAPANDI] {addr[0]}:{addr[1]} | "
                f"Aktif client sayısı: {active_clients}"
            )


def start_server() -> None:
    """
    Ana socket server döngüsü.
    """
    # Veritabanını başlat
    try:
        database.init_db()
    except Exception as e:
        print(f"[HATA] Veritabanı başlatılamadı: {e}")
        return

    print("\n" + "=" * 60)
    print("STOK YÖNETİM SUNUCUSU BAŞLATILDI")
    print("=" * 60)
    print(f"Host: {HOST}")
    print(f"Port: {PORT}")
    print(f"Maksimum Client: {MAX_CLIENTS}")
    print("Başlatma Zamanı:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 60 + "\n")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen(MAX_CLIENTS)

        print("[BEKLEMEDE] Client bağlantıları dinleniyor...")

        try:
            while True:
                conn, addr = server_socket.accept()
                client_thread = threading.Thread(
                    target=handle_client, args=(conn, addr), daemon=True
                )
                client_thread.start()
        except KeyboardInterrupt:
            print("\n[ÇIKIŞ] Server kapatılıyor...")
        except Exception as e:
            print(f"[HATA] Sunucu hatası: {e}")


if __name__ == "__main__":
    start_server()


