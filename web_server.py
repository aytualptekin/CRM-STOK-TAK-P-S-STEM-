"""
web_server.py
Flask tabanlı web sunucusu
Müşterilerin kategorilere göre ürünleri görüntüleyip satın alma yapabileceği web arayüzü
"""

from flask import Flask, render_template, jsonify, request, session, redirect, url_for
import database
import socket
import json
import webbrowser
import threading
import time
from datetime import datetime
from collections import defaultdict
from urllib.parse import quote
import hashlib

# PyInstaller için template ve static klasör yollarını ayarla
import sys
import os

# Exe içinde çalışıyorsa (PyInstaller)
if getattr(sys, 'frozen', False):
    # Exe dosyasının bulunduğu klasör
    base_path = sys._MEIPASS
    template_folder = os.path.join(base_path, 'templates')
    static_folder = os.path.join(base_path, 'static')
else:
    # Normal Python script olarak çalışıyorsa
    template_folder = 'templates'
    static_folder = 'static'

app = Flask(__name__, template_folder=template_folder, static_folder=static_folder)
app.secret_key = 'stok_yonetim_sistemi_secret_key_2024'  # Session için

# Template filter: URL encoding için
@app.template_filter('urlencode_path')
def urlencode_path_filter(s):
    """Kategori adını URL path için encode eder"""
    return quote(str(s), safe='')

# Socket server ayarları (server.py ile aynı)
SOCKET_HOST = "localhost"
SOCKET_PORT = 8888

# Aktif kullanıcı takibi
active_users = defaultdict(lambda: {'last_activity': datetime.now()})
active_users_lock = threading.Lock()

# Kritik stok eşiği
CRITICAL_THRESHOLD = 10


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


def is_critical_stock(quantity: int) -> bool:
    """
    Stok miktarının kritik seviyede olup olmadığını kontrol eder.
    """
    return quantity <= CRITICAL_THRESHOLD


def send_urgent_supply_notification_to_server(notification: Dict[str, Any]) -> None:
    """
    Server'a kritik stok bildirimi gönderir (server tedarik client'larına iletir).
    
    Args:
        notification (Dict): Bildirim verisi
    """
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(3)
        client_socket.connect((SOCKET_HOST, SOCKET_PORT))
        
        # Server'a bildirim mesajı gönder
        request_data = {
            "type": "forward_supply_notification",
            "notification": notification
        }
        
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        # Yanıtı al
        response_data = client_socket.recv(1024)
        client_socket.close()
        
        try:
            response = json.loads(response_data.decode('utf-8'))
            if response.get("success", False):
                print(f"[BİLDİRİM] Server'a kritik stok bildirimi gönderildi: {notification.get('product_name')}")
        except:
            pass
    
    except Exception as e:
        print(f"[HATA] Server'a bildirim gönderilemedi: {e}")


def send_urgent_supply_notification(product_name: str, quantity: int, category_name: str, price: float, previous_quantity: int = None) -> None:
    """
    Kritik stokta olan ürünler için tedarik sistemine acil bildirim gönderir.
    """
    if not is_critical_stock(quantity):
        return
    
    status = analyze_stock_status(quantity)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Acil uyarı mesajı
    if previous_quantity is not None and previous_quantity > 10 and quantity <= 10:
        # Satın alma sonrası kritik seviyeye düştü
        urgency_message = "ACİL STOK YENİLE"
        detail_message = f"Ürün satın alındıktan sonra kritik seviyeye düştü! Önceki stok: {previous_quantity} adet"
    else:
        urgency_message = "KRİTİK STOK UYARISI"
        detail_message = f"Mevcut stok kritik seviyede"
    
    notification = {
        "type": "urgent_supply_notification",
        "urgency": urgency_message,
        "product_name": product_name,
        "quantity": quantity,
        "category": category_name,
        "price": price,
        "status": status,
        "timestamp": timestamp,
        "message": f"{urgency_message}: {product_name} - Mevcut stok: {quantity} adet - Durum: {status} - {detail_message}"
    }
    
    # Konsola acil uyarı yazdır
    print("\n" + "!" * 80)
    print("!" * 80)
    print(f"!!! {urgency_message} !!!")
    print("!" * 80)
    print("TEDARİK SİSTEMİNE ACİL BİLDİRİM GÖNDERİLDİ (WEB SATIN ALMA)")
    print("=" * 80)
    print(f"Ürün Adı: {product_name}")
    print(f"Kategori: {category_name}")
    print(f"Mevcut Stok: {quantity} adet")
    if previous_quantity is not None:
        print(f"Önceki Stok: {previous_quantity} adet")
    print(f"Fiyat: {price:.2f} TL")
    print(f"Durum: {status}")
    print(f"Zaman: {timestamp}")
    print(f"Detay: {detail_message}")
    print("=" * 80)
    print("!" * 80)
    print("!" * 80 + "\n")
    
    # Server'a bildirim gönder (server tedarik client'larına iletir)
    send_urgent_supply_notification_to_server(notification)


def update_active_user():
    """
    Aktif kullanıcı sayısını günceller
    """
    if 'user_id' not in session:
        session['user_id'] = f"user_{time.time()}_{id(session)}"
    
    user_id = session['user_id']
    with active_users_lock:
        active_users[user_id]['last_activity'] = datetime.now()
    
    return user_id


def get_active_user_count():
    """
    Son 5 dakika içinde aktif olan kullanıcı sayısını döner
    """
    with active_users_lock:
        now = datetime.now()
        # Son 5 dakika içinde aktif olan kullanıcıları say
        active_count = sum(1 for user_data in active_users.values() 
                          if (now - user_data['last_activity']).total_seconds() < 300)
        return active_count


@app.before_request
def before_request():
    """
    Her istekten önce aktif kullanıcıyı güncelle
    """
    update_active_user()


def send_stock_update_to_server(product_name: str, quantity: int, category_name: str = None, price: float = None) -> dict:
    """
    Socket server'a stok güncelleme isteği gönderir.
    
    Args:
        product_name (str): Ürün adı
        quantity (int): Yeni stok miktarı
        category_name (str): Ürün kategorisi (opsiyonel, mevcut değer korunur)
        price (float): Ürün fiyatı (opsiyonel, mevcut değer korunur)
        
    Returns:
        dict: Server yanıtı
    """
    try:
        # Eğer kategori ve fiyat verilmemişse, mevcut değerleri al
        if category_name is None or price is None:
            product_info = database.get_product_info(product_name)
            if product_info:
                current_stock, current_category, current_price = product_info
                if category_name is None:
                    category_name = current_category
                if price is None:
                    price = current_price
            else:
                # Ürün bulunamazsa varsayılan değerler
                if category_name is None:
                    category_name = "Genel"
                if price is None:
                    price = 0.0
        
        # Socket server'a bağlan
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(5)
        client_socket.connect((SOCKET_HOST, SOCKET_PORT))
        
        # İstek verisini hazırla (kategori ve fiyat bilgisi ile)
        request_data = {
            "product_name": product_name,
            "quantity": quantity,
            "category_name": category_name,
            "price": price
        }
        
        # JSON'a çevir ve gönder
        request_json = json.dumps(request_data, ensure_ascii=False)
        client_socket.send(request_json.encode('utf-8'))
        
        # Server yanıtını al
        response_data = client_socket.recv(4096)
        client_socket.close()
        
        if response_data:
            response = json.loads(response_data.decode('utf-8'))
            return response
        else:
            return {"success": False, "message": "Server'dan yanıt alınamadı"}
    
    except ConnectionRefusedError:
        return {"success": False, "message": "Socket server'a bağlanılamadı. Server'ın çalıştığından emin olun."}
    except Exception as e:
        return {"success": False, "message": f"Bağlantı hatası: {str(e)}"}


@app.route('/')
def index():
    """
    Ana sayfa - Kategorileri listeler
    """
    categories = database.get_all_categories()
    cart_count = sum(item.get('quantity', 0) for item in session.get('cart', []))
    return render_template('index.html', categories=categories, cart_count=cart_count or 0)


@app.route('/category/<path:category_name>')
def category_page(category_name):
    """
    Kategori sayfası - Belirli bir kategorideki ürünleri listeler
    
    Args:
        category_name (str): Kategori adı (URL encoded olabilir)
    """
    # URL'den gelen kategori adını decode et
    from urllib.parse import unquote
    try:
        decoded_name = unquote(category_name)
        # Kategori adını temizle ve doğrula
        category_name = decoded_name.strip()
    except Exception as e:
        print(f"[HATA] Kategori decode hatası: {e}")
        category_name = category_name.strip()
    
    products = database.get_products_by_category(category_name)
    categories = database.get_all_categories()
    cart_count = sum(item.get('quantity', 0) for item in session.get('cart', []))
    
    # Ürünleri tuple formatından dict formatına çevir (template için)
    products_list = []
    for product_tuple in products:
        if len(product_tuple) == 3:
            name, stock, price = product_tuple
            products_list.append({
                'name': name,
                'stock': int(stock) if stock is not None else 0,
                'price': float(price) if price is not None else 0.0
            })
        else:
            # Eski format desteği (geriye dönük uyumluluk)
            name, stock = product_tuple[:2]
            products_list.append({
                'name': name,
                'stock': int(stock) if stock is not None else 0,
                'price': 0.0
            })
    
    return render_template('category.html', 
                         category_name=category_name, 
                         products=products_list,
                         categories=categories,
                         cart_count=cart_count or 0)


@app.route('/api/purchase', methods=['POST'])
def purchase():
    """
    Satın alma API endpoint'i
    Müşteri bir ürün satın aldığında stoku azaltır
    
    Request JSON:
        {
            "product_name": "Laptop",
            "quantity": 2
        }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "message": "Geçersiz veri"}), 400
        
        product_name = data.get("product_name", "").strip()
        quantity = data.get("quantity", 0)
        
        # Veri doğrulama
        if not product_name:
            return jsonify({"success": False, "message": "Ürün adı boş olamaz"}), 400
        
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({"success": False, "message": "Geçerli bir miktar giriniz"}), 400
        
        # Mevcut stoku kontrol et
        current_stock = database.get_stock(product_name)
        
        if current_stock is None:
            return jsonify({"success": False, "message": "Ürün bulunamadı"}), 404
        
        if current_stock < quantity:
            return jsonify({
                "success": False, 
                "message": f"Yeterli stok yok. Mevcut stok: {current_stock} adet"
            }), 400
        
        # Ürün bilgilerini al (kategori ve fiyat için)
        product_info = database.get_product_info(product_name)
        if not product_info:
            return jsonify({"success": False, "message": "Ürün bilgisi alınamadı"}), 500
        
        current_stock_db, current_category, current_price = product_info
        
        # Önceki stok miktarını kaydet (kritik stok kontrolü için)
        previous_stock = current_stock
        
        # Stoku azalt
        new_quantity = current_stock - quantity
        success = database.decrease_stock(product_name, quantity)
        
        if not success:
            return jsonify({"success": False, "message": "Stok güncellenirken hata oluştu"}), 500
        
        # Kritik stok kontrolü ve acil bildirim
        if is_critical_stock(new_quantity):
            send_urgent_supply_notification(
                product_name, 
                new_quantity, 
                current_category, 
                current_price,
                previous_quantity=previous_stock
            )
        
        # Socket server'a güncelleme gönder (kategori ve fiyat bilgisi ile)
        # Mevcut kategori ve fiyat korunur
        socket_response = send_stock_update_to_server(product_name, new_quantity, current_category, current_price)
        
        return jsonify({
            "success": True,
            "message": f"Satın alma başarılı! {product_name} ürününden {quantity} adet satın alındı.",
            "product_name": product_name,
            "purchased_quantity": quantity,
            "remaining_stock": new_quantity
        })
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Sunucu hatası: {str(e)}"}), 500


@app.route('/api/categories')
def api_categories():
    """
    Tüm kategorileri JSON formatında döner
    """
    categories = database.get_all_categories()
    return jsonify({"categories": categories})


@app.route('/api/products/<path:category_name>')
def api_products(category_name):
    """
    Belirli bir kategorideki ürünleri JSON formatında döner
    
    Args:
        category_name (str): Kategori adı (URL encoded olabilir)
    """
    # URL'den gelen kategori adını decode et
    from urllib.parse import unquote
    try:
        category_name = unquote(category_name).strip()
    except Exception as e:
        print(f"[HATA] API kategori decode hatası: {e}")
        category_name = category_name.strip()
    
    products = database.get_products_by_category(category_name)
    products_list = [{"name": name, "stock": stock, "price": price} for name, stock, price in products]
    return jsonify({"products": products_list})


@app.route('/api/cart/add', methods=['POST'])
def add_to_cart():
    """
    Sepete ürün ekler
    """
    try:
        data = request.get_json()
        product_name = data.get("product_name", "").strip()
        quantity = int(data.get("quantity", 1))
        
        if not product_name:
            return jsonify({"success": False, "message": "Ürün adı boş olamaz"}), 400
        
        if quantity <= 0:
            return jsonify({"success": False, "message": "Miktar 0'dan büyük olmalı"}), 400
        
        # Ürün bilgilerini al
        product_info = database.get_product_info(product_name)
        if not product_info:
            return jsonify({"success": False, "message": "Ürün bulunamadı"}), 404
        
        stock, category, price = product_info
        
        if quantity > stock:
            return jsonify({"success": False, "message": f"Yeterli stok yok. Mevcut: {stock} adet"}), 400
        
        # Session'da sepeti al
        if 'cart' not in session:
            session['cart'] = []
        
        cart = session['cart']
        
        # Ürün sepette var mı kontrol et
        found = False
        for item in cart:
            if item['product_name'] == product_name:
                item['quantity'] += quantity
                found = True
                break
        
        if not found:
            cart.append({
                'product_name': product_name,
                'quantity': quantity,
                'price': price,
                'category': category
            })
        
        session['cart'] = cart
        
        return jsonify({
            "success": True,
            "message": f"{product_name} sepete eklendi",
            "cart_count": sum(item['quantity'] for item in cart)
        })
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Hata: {str(e)}"}), 500


@app.route('/api/cart')
def get_cart():
    """
    Sepet içeriğini döner
    """
    cart = session.get('cart', [])
    total = sum(item['price'] * item['quantity'] for item in cart)
    
    return jsonify({
        "cart": cart,
        "total": total,
        "item_count": sum(item['quantity'] for item in cart)
    })


@app.route('/api/cart/update', methods=['POST'])
def update_cart_item():
    """
    Sepetteki ürün miktarını günceller
    """
    try:
        data = request.get_json()
        product_name = data.get("product_name", "").strip()
        quantity = data.get("quantity", 0)
        
        if not product_name:
            return jsonify({"success": False, "message": "Ürün adı belirtilmedi"}), 400
        
        if not isinstance(quantity, int) or quantity <= 0:
            return jsonify({"success": False, "message": "Geçerli bir miktar giriniz"}), 400
        
        if 'cart' not in session:
            return jsonify({"success": False, "message": "Sepet boş"}), 400
        
        cart = session['cart']
        
        # Ürünü bul ve miktarını güncelle
        found = False
        for item in cart:
            if item['product_name'] == product_name:
                # Stok kontrolü
                current_stock = database.get_stock(product_name)
                if current_stock is None:
                    return jsonify({"success": False, "message": "Ürün bulunamadı"}), 404
                
                if quantity > current_stock:
                    return jsonify({
                        "success": False,
                        "message": f"Yeterli stok yok. Mevcut stok: {current_stock} adet"
                    }), 400
                
                item['quantity'] = quantity
                found = True
                break
        
        if not found:
            return jsonify({"success": False, "message": "Ürün sepette bulunamadı"}), 404
        
        session['cart'] = cart
        
        # Toplam hesapla
        total = sum(item['price'] * item['quantity'] for item in cart)
        
        return jsonify({
            "success": True,
            "message": "Miktar güncellendi",
            "cart_count": sum(item['quantity'] for item in cart),
            "total": total
        })
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Hata: {str(e)}"}), 500


@app.route('/api/cart/remove', methods=['POST'])
def remove_from_cart():
    """
    Sepetten ürün çıkarır
    """
    try:
        data = request.get_json()
        product_name = data.get("product_name", "").strip()
        
        if 'cart' not in session:
            return jsonify({"success": False, "message": "Sepet boş"}), 400
        
        cart = session['cart']
        cart = [item for item in cart if item['product_name'] != product_name]
        session['cart'] = cart
        
        return jsonify({
            "success": True,
            "message": "Ürün sepetten çıkarıldı",
            "cart_count": sum(item['quantity'] for item in cart)
        })
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Hata: {str(e)}"}), 500


@app.route('/api/cart/clear', methods=['POST'])
def clear_cart():
    """
    Sepeti temizler
    """
    session['cart'] = []
    return jsonify({"success": True, "message": "Sepet temizlendi"})


@app.route('/api/cart/checkout', methods=['POST'])
def checkout():
    """
    Sepetteki tüm ürünleri satın alır
    """
    try:
        cart = session.get('cart', [])
        
        if not cart:
            return jsonify({"success": False, "message": "Sepet boş"}), 400
        
        # İndirim kontrolü
        discount_id = None
        discount_percent = 0.0
        if 'user_id' in session:
            data = request.get_json() or {}
            discount_id = data.get('discount_id')
            if discount_id:
                user_id = session['user_id']
                discounts = database.get_user_discounts(user_id, unused_only=True)
                discount = next((d for d in discounts if d[0] == discount_id), None)
                if discount:
                    discount_percent = discount[1]
        
        purchased_items = []
        total_amount = 0
        errors = []
        
        # Her ürün için satın alma işlemi yap
        for item in cart:
            product_name = item['product_name']
            quantity = item['quantity']
            
            # Stok kontrolü
            current_stock = database.get_stock(product_name)
            if current_stock is None:
                errors.append(f"{product_name}: Ürün bulunamadı")
                continue
            
            if current_stock < quantity:
                errors.append(f"{product_name}: Yeterli stok yok (Mevcut: {current_stock})")
                continue
            
            # Ürün bilgilerini al (kategori ve fiyat için)
            product_info = database.get_product_info(product_name)
            if not product_info:
                errors.append(f"{product_name}: Ürün bilgisi alınamadı")
                continue
            
            current_stock_db, current_category, current_price = product_info
            
            # Önceki stok miktarını kaydet (kritik stok kontrolü için)
            previous_stock = current_stock
            
            # Stoku azalt
            success = database.decrease_stock(product_name, quantity)
            if success:
                new_quantity = current_stock - quantity
                
                # Kritik stok kontrolü ve acil bildirim
                if is_critical_stock(new_quantity):
                    send_urgent_supply_notification(
                        product_name, 
                        new_quantity, 
                        current_category, 
                        current_price,
                        previous_quantity=previous_stock
                    )
                # Socket server'a güncelleme gönder (kategori ve fiyat bilgisi ile)
                send_stock_update_to_server(product_name, new_quantity, current_category, current_price)
                
                purchased_items.append({
                    'product_name': product_name,
                    'quantity': quantity,
                    'price': item['price'],
                    'subtotal': item['price'] * quantity
                })
                total_amount += item['price'] * quantity
            else:
                errors.append(f"{product_name}: Stok güncellenemedi")
        
        # İndirim uygula
        discount_amount = 0.0
        if discount_percent > 0:
            discount_amount = (total_amount * discount_percent) / 100
            total_amount -= discount_amount
            
            # İndirimi kullanıldı olarak işaretle
            if discount_id:
                database.use_discount(discount_id, session['user_id'])
        
        # Sepeti temizle
        session['cart'] = []
        
        if errors:
            return jsonify({
                "success": False,
                "message": "Bazı ürünler satın alınamadı",
                "errors": errors,
                "purchased": purchased_items,
                "total": total_amount + discount_amount,
                "discount_amount": discount_amount,
                "final_total": total_amount
            }), 400
        
        message = f"{len(purchased_items)} ürün başarıyla satın alındı!"
        if discount_amount > 0:
            message += f" %{discount_percent:.0f} indirim uygulandı. İndirim: {discount_amount:.2f} TL"
        
        return jsonify({
            "success": True,
            "message": message,
            "purchased": purchased_items,
            "total": total_amount + discount_amount,
            "discount_amount": discount_amount,
            "discount_percent": discount_percent,
            "final_total": total_amount
        })
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Sunucu hatası: {str(e)}"}), 500


@app.route('/cart')
def cart_page():
    """
    Sepet sayfası
    """
    cart = session.get('cart', [])
    total = sum(item.get('price', 0) * item.get('quantity', 0) for item in cart)
    user_logged_in = 'user_id' in session
    username = session.get('username', None)
    return render_template('cart.html', cart=cart, total=total or 0.0, user_logged_in=user_logged_in, username=username)


def hash_password(password: str) -> str:
    """
    Şifreyi hash'ler (basit SHA256, production'da bcrypt kullanılmalı)
    """
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Kullanıcı giriş sayfası
    """
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        if not username or not password:
            if request.is_json:
                return jsonify({"success": False, "message": "Kullanıcı adı ve şifre gerekli"}), 400
            return render_template('login.html', error="Kullanıcı adı ve şifre gerekli")
        
        # Kullanıcıyı veritabanından bul
        user = database.get_user_by_username(username)
        
        if not user:
            if request.is_json:
                return jsonify({"success": False, "message": "Kullanıcı adı veya şifre hatalı"}), 401
            return render_template('login.html', error="Kullanıcı adı veya şifre hatalı")
        
        user_id, db_username, email, password_hash, full_name, created_at, last_login = user
        
        # Şifre kontrolü
        if hash_password(password) != password_hash:
            if request.is_json:
                return jsonify({"success": False, "message": "Kullanıcı adı veya şifre hatalı"}), 401
            return render_template('login.html', error="Kullanıcı adı veya şifre hatalı")
        
        # Giriş başarılı - session'a kaydet
        session['user_id'] = user_id
        session['username'] = db_username
        session['email'] = email
        if full_name:
            session['full_name'] = full_name
        
        # Son giriş zamanını güncelle
        database.update_user_last_login(user_id)
        
        if request.is_json:
            return jsonify({
                "success": True,
                "message": "Giriş başarılı",
                "username": db_username
            })
        
        # Redirect
        next_page = request.args.get('next', '/')
        return redirect(next_page)
    
    # GET request - login sayfasını göster
    if 'user_id' in session:
        return redirect('/')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """
    Kullanıcı kayıt sayfası
    """
    if request.method == 'POST':
        data = request.get_json() if request.is_json else request.form
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        password_confirm = data.get('password_confirm', '').strip()
        full_name = data.get('full_name', '').strip()
        
        # Validasyon
        if not username or not email or not password:
            error_msg = "Tüm alanlar doldurulmalıdır"
            if request.is_json:
                return jsonify({"success": False, "message": error_msg}), 400
            return render_template('register.html', error=error_msg)
        
        if password != password_confirm:
            error_msg = "Şifreler eşleşmiyor"
            if request.is_json:
                return jsonify({"success": False, "message": error_msg}), 400
            return render_template('register.html', error=error_msg)
        
        if len(password) < 6:
            error_msg = "Şifre en az 6 karakter olmalıdır"
            if request.is_json:
                return jsonify({"success": False, "message": error_msg}), 400
            return render_template('register.html', error=error_msg)
        
        # Kullanıcı adı veya e-posta zaten kullanılıyor mu kontrol et
        if database.get_user_by_username(username):
            error_msg = "Bu kullanıcı adı zaten kullanılıyor"
            if request.is_json:
                return jsonify({"success": False, "message": error_msg}), 400
            return render_template('register.html', error=error_msg)
        
        if database.get_user_by_email(email):
            error_msg = "Bu e-posta adresi zaten kayıtlı"
            if request.is_json:
                return jsonify({"success": False, "message": error_msg}), 400
            return render_template('register.html', error=error_msg)
        
        # Kullanıcı oluştur
        password_hash = hash_password(password)
        success = database.create_user(username, email, password_hash, full_name)
        
        if not success:
            error_msg = "Kayıt işlemi başarısız oldu"
            if request.is_json:
                return jsonify({"success": False, "message": error_msg}), 500
            return render_template('register.html', error=error_msg)
        
        if request.is_json:
            return jsonify({
                "success": True,
                "message": "Kayıt başarılı! Giriş yapabilirsiniz."
            })
        
        return redirect(url_for('login', registered='true'))
    
    # GET request - register sayfasını göster
    if 'user_id' in session:
        return redirect('/')
    registered = request.args.get('registered', 'false') == 'true'
    return render_template('register.html', registered=registered)


@app.route('/logout', methods=['POST', 'GET'])
def logout():
    """
    Kullanıcı çıkış işlemi
    """
    session.clear()
    if request.is_json or request.method == 'POST':
        return jsonify({"success": True, "message": "Çıkış yapıldı"})
    return redirect('/')


@app.route('/game')
def game_page():
    """
    Oyun sayfası
    """
    if 'user_id' not in session:
        return redirect(url_for('login', next='/game'))
    
    user_id = session['user_id']
    can_play = database.can_play_game(user_id)
    discounts = database.get_user_discounts(user_id, unused_only=True)
    
    return render_template('game.html', 
                         can_play=can_play, 
                         discounts=discounts,
                         username=session.get('username'))


@app.route('/api/game/status', methods=['GET'])
def game_status():
    """
    Oyun durumunu döner (24 saat kontrolü)
    """
    if 'user_id' not in session:
        return jsonify({"success": False, "message": "Giriş yapmalısınız"}), 401
    
    user_id = session['user_id']
    can_play = database.can_play_game(user_id)
    discounts = database.get_user_discounts(user_id, unused_only=True)
    
    return jsonify({
        "success": True,
        "can_play": can_play,
        "discounts": [{"id": d[0], "percent": d[1], "created_at": d[3]} for d in discounts]
    })


@app.route('/api/game/play', methods=['POST'])
def play_game():
    """
    Oyun oynama endpoint'i
    Basit toplama işlemi oyunu
    """
    if 'user_id' not in session:
        return jsonify({"success": False, "message": "Giriş yapmalısınız"}), 401
    
    user_id = session['user_id']
    
    # 24 saat kontrolü
    if not database.can_play_game(user_id):
        return jsonify({
            "success": False, 
            "message": "24 saat içinde zaten oyun oynadınız. Lütfen yarın tekrar deneyin."
        }), 400
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "Geçersiz veri"}), 400
        
        user_answer = data.get("answer")
        num1 = data.get("num1")
        num2 = data.get("num2")
        
        if user_answer is None or num1 is None or num2 is None:
            return jsonify({"success": False, "message": "Eksik veri"}), 400
        
        try:
            user_answer = int(user_answer)
            num1 = int(num1)
            num2 = int(num2)
        except (ValueError, TypeError):
            return jsonify({"success": False, "message": "Geçersiz sayı"}), 400
        
        correct_answer = num1 + num2
        is_correct = user_answer == correct_answer
        
        # Oyun denemesini kaydet
        database.record_game_attempt(user_id)
        
        if is_correct:
            # Rastgele indirim kazan (%5, %10, %15)
            import random
            discount_percent = random.choice([5, 10, 15])
            database.add_user_discount(user_id, discount_percent)
            
            return jsonify({
                "success": True,
                "correct": True,
                "message": f"Tebrikler! Doğru cevap! %{discount_percent} indirim kazandınız!",
                "discount_percent": discount_percent
            })
        else:
            return jsonify({
                "success": True,
                "correct": False,
                "message": f"Yanlış cevap. Doğru cevap: {correct_answer}",
                "correct_answer": correct_answer
            })
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Sunucu hatası: {str(e)}"}), 500


# Tarayıcı açıldı mı kontrolü için global flag
_browser_opened = False

def open_browser():
    """
    Tarayıcıyı otomatik açar (1 saniye gecikme ile)
    Sadece bir kez açılmasını garanti eder
    Tarayıcı açıldıktan sonra terminal penceresi kapanır (Flask arka planda çalışmaya devam eder)
    """
    global _browser_opened
    if _browser_opened:
        return
    
    time.sleep(1.5)  # Server'ın başlaması için bekle
    webbrowser.open('http://localhost:5000')
    _browser_opened = True
    
    # Windows'ta terminal penceresini kapat (Flask arka planda çalışmaya devam eder)
    try:
        import sys
        if sys.platform == 'win32':
            import ctypes
            # Konsol penceresini kapat
            kernel32 = ctypes.windll.kernel32
            user32 = ctypes.windll.user32
            hwnd = kernel32.GetConsoleWindow()
            if hwnd:
                # Terminal penceresini gizle (arka planda çalışmaya devam eder)
                user32.ShowWindow(hwnd, 0)  # SW_HIDE = 0 (pencereyi gizle)
    except:
        pass  # Hata olursa sessizce devam et


if __name__ == '__main__':
    # Veritabanını başlat
    try:
        database.init_db()
        print("[WEB SERVER] Veritabanı hazırlandı")
    except Exception as e:
        print(f"[WEB SERVER HATA] Veritabanı başlatılamadı: {e}")
    
    print("\n" + "=" * 60)
    print("WEB SUNUCUSU BAŞLATILDI")
    print("=" * 60)
    print("Tarayıcı otomatik olarak açılacak...")
    print("Manuel açmak için: http://localhost:5000")
    print("Çıkmak için Ctrl+C basın")
    print("=" * 60 + "\n")
    
    # Aktif kullanıcı sayısını socket server'a gönder
    def send_active_users_to_server():
        while True:
            time.sleep(30)  # Her 30 saniyede bir güncelle
            try:
                active_count = get_active_user_count()
                # Socket server'a aktif kullanıcı sayısını gönder
                try:
                    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    client_socket.settimeout(3)
                    client_socket.connect((SOCKET_HOST, SOCKET_PORT))
                    
                    # Özel mesaj tipi ile aktif kullanıcı sayısını gönder
                    message = {
                        "type": "web_user_count",
                        "count": active_count
                    }
                    
                    client_socket.send(json.dumps(message).encode('utf-8'))
                    client_socket.recv(1024)  # Yanıtı al (bekleme için)
                    client_socket.close()
                except:
                    pass  # Socket server bağlantısı başarısız olursa sessizce devam et
            except:
                pass
    
    # Arka planda aktif kullanıcı sayısını socket server'a gönder
    user_monitor_thread = threading.Thread(target=send_active_users_to_server, daemon=True)
    user_monitor_thread.start()
    
    # Tarayıcıyı otomatik aç (arka planda, sadece bir kez)
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # Flask sunucusunu başlat (use_reloader=False ile reload'da tarayıcı tekrar açılmasın)
    app.run(host='localhost', port=5000, debug=True, use_reloader=False)

