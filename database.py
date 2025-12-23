"""
database.py
SQLite veritabanı yönetim modülü
Stok verilerinin kalıcı olarak saklanması için gerekli fonksiyonları içerir.
"""

import sqlite3
import os
from typing import Optional, List, Tuple


# Veritabanı dosya yolu
DB_FILE = "stock_database.db"


def get_connection() -> sqlite3.Connection:
    """
    SQLite veritabanı bağlantısı oluşturur.
    
    Returns:
        sqlite3.Connection: Veritabanı bağlantı nesnesi
    """
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # Sözlük benzeri erişim için
    return conn


def init_db() -> None:
    """
    Veritabanını ve gerekli tabloları oluşturur.
    Eğer tablo zaten varsa, mevcut yapıyı günceller (migration).
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Önce mevcut stock tablosunu kontrol et
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='stock'
        """)
        table_exists = cursor.fetchone()
        
        if table_exists:
            # Tablo varsa, eksik kolonları kontrol et ve ekle
            cursor.execute("PRAGMA table_info(stock)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'category_name' not in columns:
                # Eski tabloya category_name kolonu ekle (migration)
                print("[DATABASE] Eski tablo tespit edildi, kategori kolonu ekleniyor...")
                cursor.execute("""
                    ALTER TABLE stock 
                    ADD COLUMN category_name TEXT NOT NULL DEFAULT 'Genel'
                """)
                print("[DATABASE] Migration tamamlandı: category_name kolonu eklendi")
            
            if 'price' not in columns:
                # Eski tabloya price kolonu ekle (migration)
                print("[DATABASE] Fiyat kolonu ekleniyor...")
                cursor.execute("""
                    ALTER TABLE stock 
                    ADD COLUMN price REAL NOT NULL DEFAULT 0.0
                """)
                print("[DATABASE] Migration tamamlandı: price kolonu eklendi")
        else:
            # Tablo yoksa yeni oluştur
            cursor.execute("""
                CREATE TABLE stock (
                    product_name TEXT PRIMARY KEY,
                    quantity INTEGER NOT NULL DEFAULT 0,
                    category_name TEXT NOT NULL DEFAULT 'Genel',
                    price REAL NOT NULL DEFAULT 0.0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        
        # Kategoriler tablosunu oluştur
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                category_name TEXT PRIMARY KEY,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Kullanıcılar tablosunu oluştur
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP
            )
        """)
        
        # Departman ürün kayıtları tablosunu oluştur (hangi departman hangi ürünleri girdi)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS department_products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department_id TEXT NOT NULL,
                product_name TEXT NOT NULL,
                category_name TEXT NOT NULL,
                price REAL NOT NULL DEFAULT 0.0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(department_id, product_name)
            )
        """)
        
        # Kullanıcı indirimleri tablosunu oluştur
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_discounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                discount_percent REAL NOT NULL,
                used BOOLEAN NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                used_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Oyun denemeleri tablosunu oluştur (24 saat kontrolü için)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS game_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                last_attempt TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(user_id)
            )
        """)
        
        # Varsayılan kategorileri ekle (eğer yoksa)
        default_categories = [
            ("Elektronik", "Elektronik ürünler"),
            ("Bilgisayar", "Bilgisayar ve aksesuarları"),
            ("Mobilya", "Ofis ve ev mobilyaları"),
            ("Kırtasiye", "Kırtasiye malzemeleri"),
            ("Genel", "Diğer ürünler")
        ]
        
        for cat_name, cat_desc in default_categories:
            cursor.execute("""
                INSERT OR IGNORE INTO categories (category_name, description)
                VALUES (?, ?)
            """, (cat_name, cat_desc))
        
        conn.commit()
        print(f"[DATABASE] Veritabanı başarıyla hazırlandı: {DB_FILE}")
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Veritabanı oluşturulurken hata: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def get_stock(product_name: str) -> Optional[int]:
    """
    Belirtilen ürünün stok miktarını veritabanından getirir.
    
    Args:
        product_name (str): Ürün adı
        
    Returns:
        Optional[int]: Stok miktarı, ürün bulunamazsa None
    """
    if not product_name or not isinstance(product_name, str):
        return None
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT quantity FROM stock WHERE product_name = ?", (product_name,))
        result = cursor.fetchone()
        
        if result:
            return result['quantity']
        return None
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Stok okunurken hata: {e}")
        return None
    finally:
        conn.close()


def update_stock(product_name: str, quantity: int, category_name: str = "Genel", price: float = 0.0) -> bool:
    """
    Ürün stok miktarını günceller. Eğer ürün yoksa yeni kayıt oluşturur.
    
    Args:
        product_name (str): Ürün adı
        quantity (int): Yeni stok miktarı
        category_name (str): Ürün kategorisi (varsayılan: "Genel")
        price (float): Ürün fiyatı (varsayılan: 0.0)
        
    Returns:
        bool: İşlem başarılı ise True, aksi halde False
    """
    if not product_name or not isinstance(product_name, str):
        return False
    
    if not isinstance(quantity, int) or quantity < 0:
        return False
    
    if not category_name or not isinstance(category_name, str):
        category_name = "Genel"
    
    if not isinstance(price, (int, float)) or price < 0:
        price = 0.0
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Önce ürün var mı kontrol et
        cursor.execute("SELECT quantity, category_name, price FROM stock WHERE product_name = ?", (product_name,))
        existing = cursor.fetchone()
        
        if existing:
            # Güncelle (kategori ve fiyat değişebilir)
            cursor.execute("""
                UPDATE stock 
                SET quantity = ?, category_name = ?, price = ?, last_updated = CURRENT_TIMESTAMP 
                WHERE product_name = ?
            """, (quantity, category_name, price, product_name))
        else:
            # Yeni kayıt ekle
            cursor.execute("""
                INSERT INTO stock (product_name, quantity, category_name, price, last_updated)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (product_name, quantity, category_name, price))
        
        conn.commit()
        return True
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Stok güncellenirken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_all_stock() -> List[Tuple[str, int, str, float]]:
    """
    Tüm ürünlerin stok bilgilerini getirir.
    
    Returns:
        List[Tuple[str, int, str, float]]: (ürün_adı, stok_miktarı, kategori, fiyat) çiftlerinden oluşan liste
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT product_name, quantity, category_name, price FROM stock ORDER BY category_name, product_name")
        results = cursor.fetchall()
        
        # Tuple listesine dönüştür
        stock_list = [(row['product_name'], row['quantity'], row['category_name'], row['price']) for row in results]
        return stock_list
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Tüm stoklar okunurken hata: {e}")
        return []
    finally:
        conn.close()


def get_products_by_category(category_name: str) -> List[Tuple[str, int, float]]:
    """
    Belirli bir kategorideki ürünleri getirir.
    
    Args:
        category_name (str): Kategori adı
        
    Returns:
        List[Tuple[str, int, float]]: (ürün_adı, stok_miktarı, fiyat) çiftlerinden oluşan liste
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT product_name, quantity, price 
            FROM stock 
            WHERE category_name = ? 
            ORDER BY product_name
        """, (category_name,))
        results = cursor.fetchall()
        
        product_list = [(row['product_name'], row['quantity'], row['price']) for row in results]
        return product_list
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Kategori ürünleri okunurken hata: {e}")
        return []
    finally:
        conn.close()


def get_product_info(product_name: str) -> Optional[Tuple[int, str, float]]:
    """
    Ürün bilgilerini getirir.
    
    Args:
        product_name (str): Ürün adı
        
    Returns:
        Optional[Tuple[int, str, float]]: (stok_miktarı, kategori, fiyat) veya None
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT quantity, category_name, price FROM stock WHERE product_name = ?", (product_name,))
        result = cursor.fetchone()
        
        if result:
            return (result['quantity'], result['category_name'], result['price'])
        return None
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Ürün bilgisi okunurken hata: {e}")
        return None
    finally:
        conn.close()


def get_all_categories() -> List[str]:
    """
    Tüm kategorileri getirir.
    
    Returns:
        List[str]: Kategori adları listesi
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT category_name FROM categories ORDER BY category_name")
        results = cursor.fetchall()
        
        categories = [row['category_name'] for row in results]
        return categories
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Kategoriler okunurken hata: {e}")
        return []
    finally:
        conn.close()


def decrease_stock(product_name: str, quantity: int) -> bool:
    """
    Ürün stok miktarını azaltır (satın alma işlemi için).
    
    Args:
        product_name (str): Ürün adı
        quantity (int): Azaltılacak miktar
        
    Returns:
        bool: İşlem başarılı ise True, aksi halde False
    """
    if not product_name or not isinstance(product_name, str):
        return False
    
    if not isinstance(quantity, int) or quantity <= 0:
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Mevcut stoku kontrol et
        cursor.execute("SELECT quantity FROM stock WHERE product_name = ?", (product_name,))
        result = cursor.fetchone()
        
        if not result:
            return False  # Ürün bulunamadı
        
        current_quantity = result['quantity']
        new_quantity = current_quantity - quantity
        
        if new_quantity < 0:
            return False  # Yeterli stok yok
        
        # Stoku güncelle
        cursor.execute("""
            UPDATE stock 
            SET quantity = ?, last_updated = CURRENT_TIMESTAMP 
            WHERE product_name = ?
        """, (new_quantity, product_name))
        
        conn.commit()
        return True
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Stok azaltılırken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def delete_product(product_name: str) -> bool:
    """
    Ürünü veritabanından siler (opsiyonel, ileride kullanılabilir).
    
    Args:
        product_name (str): Silinecek ürün adı
        
    Returns:
        bool: İşlem başarılı ise True
    """
    if not product_name or not isinstance(product_name, str):
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM stock WHERE product_name = ?", (product_name,))
        conn.commit()
        return cursor.rowcount > 0
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Ürün silinirken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def create_user(username: str, email: str, password_hash: str, full_name: str = None) -> bool:
    """
    Yeni kullanıcı oluşturur.
    
    Args:
        username (str): Kullanıcı adı
        email (str): E-posta adresi
        password_hash (str): Hash'lenmiş şifre
        full_name (str, optional): Tam ad
        
    Returns:
        bool: İşlem başarılı ise True
    """
    if not username or not email or not password_hash:
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, full_name)
            VALUES (?, ?, ?, ?)
        """, (username.strip(), email.strip().lower(), password_hash, full_name.strip() if full_name else None))
        
        conn.commit()
        return True
        
    except sqlite3.IntegrityError:
        # Kullanıcı adı veya e-posta zaten kullanılıyor
        return False
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Kullanıcı oluşturulurken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_user_by_username(username: str) -> Optional[Tuple[int, str, str, str, str, str, str]]:
    """
    Kullanıcı adına göre kullanıcı bilgilerini getirir.
    
    Args:
        username (str): Kullanıcı adı
        
    Returns:
        Optional[Tuple]: (id, username, email, password_hash, full_name, created_at, last_login) veya None
    """
    if not username:
        return None
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, username, email, password_hash, full_name, created_at, last_login
            FROM users
            WHERE username = ?
        """, (username.strip(),))
        
        result = cursor.fetchone()
        if result:
            return result
        return None
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Kullanıcı okunurken hata: {e}")
        return None
    finally:
        conn.close()


def get_user_by_email(email: str) -> Optional[Tuple[int, str, str, str, str, str, str]]:
    """
    E-posta adresine göre kullanıcı bilgilerini getirir.
    
    Args:
        email (str): E-posta adresi
        
    Returns:
        Optional[Tuple]: (id, username, email, password_hash, full_name, created_at, last_login) veya None
    """
    if not email:
        return None
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, username, email, password_hash, full_name, created_at, last_login
            FROM users
            WHERE email = ?
        """, (email.strip().lower(),))
        
        result = cursor.fetchone()
        if result:
            return result
        return None
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Kullanıcı okunurken hata: {e}")
        return None
    finally:
        conn.close()


def update_user_last_login(user_id: int) -> bool:
    """
    Kullanıcının son giriş zamanını günceller.
    
    Args:
        user_id (int): Kullanıcı ID
        
    Returns:
        bool: İşlem başarılı ise True
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            UPDATE users
            SET last_login = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (user_id,))
        
        conn.commit()
        return True
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Son giriş güncellenirken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def save_department_product(department_id: str, product_name: str, category_name: str, price: float) -> bool:
    """
    Departmanın girdiği ürünü kaydeder veya günceller.
    
    Args:
        department_id (str): Departman ID (11 veya 22)
        product_name (str): Ürün adı
        category_name (str): Kategori
        price (float): Fiyat
        
    Returns:
        bool: İşlem başarılı ise True
    """
    if not department_id or not product_name:
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT OR REPLACE INTO department_products 
            (department_id, product_name, category_name, price, last_updated)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (department_id, product_name.strip(), category_name, price))
        
        conn.commit()
        return True
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Departman ürün kaydedilirken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_department_products(department_id: str) -> List[Tuple[str, str, float]]:
    """
    Departmanın girdiği ürünleri getirir.
    
    Args:
        department_id (str): Departman ID (11 veya 22)
        
    Returns:
        List[Tuple]: (ürün_adı, kategori, fiyat) listesi
    """
    if not department_id:
        return []
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT product_name, category_name, price
            FROM department_products
            WHERE department_id = ?
            ORDER BY last_updated DESC, product_name
        """, (department_id,))
        
        results = cursor.fetchall()
        product_list = [(row['product_name'], row['category_name'], row['price']) for row in results]
        return product_list
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Departman ürünleri okunurken hata: {e}")
        return []
    finally:
        conn.close()


def can_play_game(user_id: int) -> bool:
    """
    Kullanıcının oyun oynayıp oynayamayacağını kontrol eder (24 saat kontrolü).
    
    Args:
        user_id (int): Kullanıcı ID
        
    Returns:
        bool: Oyun oynayabilirse True
    """
    if not user_id:
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT last_attempt 
            FROM game_attempts 
            WHERE user_id = ?
        """, (user_id,))
        
        result = cursor.fetchone()
        
        if not result:
            # İlk kez oynuyor
            return True
        
        # Son denemeden bu yana 24 saat geçmiş mi kontrol et
        from datetime import datetime, timedelta
        last_attempt_str = result['last_attempt']
        if isinstance(last_attempt_str, str):
            last_attempt = datetime.strptime(last_attempt_str, "%Y-%m-%d %H:%M:%S")
        else:
            last_attempt = datetime.fromisoformat(str(last_attempt_str))
        
        time_diff = datetime.now() - last_attempt
        return time_diff >= timedelta(hours=24)
        
    except Exception as e:
        print(f"[DATABASE HATA] Oyun kontrolü hatası: {e}")
        return False
    finally:
        conn.close()


def record_game_attempt(user_id: int) -> bool:
    """
    Kullanıcının oyun denemesini kaydeder.
    
    Args:
        user_id (int): Kullanıcı ID
        
    Returns:
        bool: İşlem başarılı ise True
    """
    if not user_id:
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT OR REPLACE INTO game_attempts (user_id, last_attempt)
            VALUES (?, CURRENT_TIMESTAMP)
        """, (user_id,))
        
        conn.commit()
        return True
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] Oyun denemesi kaydedilirken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def add_user_discount(user_id: int, discount_percent: float) -> bool:
    """
    Kullanıcıya indirim ekler.
    
    Args:
        user_id (int): Kullanıcı ID
        discount_percent (float): İndirim yüzdesi (5, 10, 15)
        
    Returns:
        bool: İşlem başarılı ise True
    """
    if not user_id or not discount_percent:
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO user_discounts (user_id, discount_percent, used)
            VALUES (?, ?, 0)
        """, (user_id, discount_percent))
        
        conn.commit()
        return True
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] İndirim eklenirken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_user_discounts(user_id: int, unused_only: bool = True) -> List[Tuple[int, float, bool, str, str]]:
    """
    Kullanıcının indirimlerini getirir.
    
    Args:
        user_id (int): Kullanıcı ID
        unused_only (bool): Sadece kullanılmamış indirimleri getir
        
    Returns:
        List[Tuple]: (id, discount_percent, used, created_at, used_at) listesi
    """
    if not user_id:
        return []
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        if unused_only:
            cursor.execute("""
                SELECT id, discount_percent, used, created_at, used_at
                FROM user_discounts
                WHERE user_id = ? AND used = 0
                ORDER BY created_at DESC
            """, (user_id,))
        else:
            cursor.execute("""
                SELECT id, discount_percent, used, created_at, used_at
                FROM user_discounts
                WHERE user_id = ?
                ORDER BY created_at DESC
            """, (user_id,))
        
        results = cursor.fetchall()
        return [(row['id'], row['discount_percent'], bool(row['used']), 
                 row['created_at'], row['used_at']) for row in results]
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] İndirimler okunurken hata: {e}")
        return []
    finally:
        conn.close()


def use_discount(discount_id: int, user_id: int) -> bool:
    """
    İndirimi kullanıldı olarak işaretler.
    
    Args:
        discount_id (int): İndirim ID
        user_id (int): Kullanıcı ID (güvenlik için)
        
    Returns:
        bool: İşlem başarılı ise True
    """
    if not discount_id or not user_id:
        return False
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            UPDATE user_discounts
            SET used = 1, used_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ? AND used = 0
        """, (discount_id, user_id))
        
        conn.commit()
        return cursor.rowcount > 0
        
    except sqlite3.Error as e:
        print(f"[DATABASE HATA] İndirim kullanılırken hata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


# Modül test edildiğinde veritabanını başlat
if __name__ == "__main__":
    init_db()
    print("[TEST] Veritabanı modülü test edildi.")

