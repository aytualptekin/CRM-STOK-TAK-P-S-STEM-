"""
view_database.py
Veritabanındaki tüm verileri görüntüleme aracı
"""

import database
from datetime import datetime


def print_separator(title: str = ""):
    """Ayırıcı çizgi yazdırır"""
    if title:
        print("\n" + "=" * 80)
        print(f"  {title}")
        print("=" * 80)
    else:
        print("-" * 80)


def view_all_stock():
    """Tüm stokları gösterir"""
    print_separator("STOK ÜRÜNLERİ")
    
    stock_list = database.get_all_stock()
    
    if not stock_list:
        print("  Henüz hiç ürün bulunmuyor.")
        return
    
    print(f"{'ÜRÜN ADI':<30} {'KATEGORİ':<20} {'STOK':<10} {'FİYAT':<15}")
    print("-" * 80)
    
    for product_name, quantity, category_name, price in stock_list:
        print(f"{product_name[:28]:<30} {category_name[:18]:<20} {str(quantity):<10} {price:.2f} TL")
    
    print(f"\nToplam {len(stock_list)} ürün bulundu.")


def view_all_categories():
    """Tüm kategorileri gösterir"""
    print_separator("KATEGORİLER")
    
    categories = database.get_all_categories()
    
    if not categories:
        print("  Henüz hiç kategori bulunmuyor.")
        return
    
    for i, category in enumerate(categories, 1):
        print(f"  {i}. {category}")
    
    print(f"\nToplam {len(categories)} kategori bulundu.")


def view_all_users():
    """Tüm kullanıcıları gösterir"""
    print_separator("KULLANICILAR")
    
    conn = database.get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, username, email, full_name, created_at, last_login
            FROM users
            ORDER BY created_at DESC
        """)
        
        users = cursor.fetchall()
        
        if not users:
            print("  Henüz hiç kullanıcı bulunmuyor.")
            return
        
        print(f"{'ID':<5} {'KULLANICI ADI':<20} {'E-POSTA':<30} {'AD SOYAD':<20}")
        print("-" * 80)
        
        for user in users:
            username = user['username'][:18] if user['username'] else "N/A"
            email = user['email'][:28] if user['email'] else "N/A"
            full_name = user['full_name'][:18] if user['full_name'] else "N/A"
            created = user['created_at'] if user['created_at'] else "N/A"
            last_login = user['last_login'] if user['last_login'] else "Hiç giriş yapmamış"
            
            print(f"{user['id']:<5} {username:<20} {email:<30} {full_name:<20}")
            print(f"      Oluşturulma: {created} | Son Giriş: {last_login}")
            print()
        
        print(f"Toplam {len(users)} kullanıcı bulundu.")
        
    except Exception as e:
        print(f"  [HATA] Kullanıcılar okunurken hata: {e}")
    finally:
        conn.close()


def view_department_products():
    """Departman ürünlerini gösterir"""
    print_separator("DEPARTMAN ÜRÜNLERİ")
    
    conn = database.get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT department_id, product_name, category_name, price, last_updated
            FROM department_products
            ORDER BY department_id, last_updated DESC
        """)
        
        products = cursor.fetchall()
        
        if not products:
            print("  Henüz hiç departman ürün kaydı bulunmuyor.")
            return
        
        current_dept = None
        for product in products:
            dept_id = product['department_id']
            if current_dept != dept_id:
                if current_dept is not None:
                    print()
                print(f"\n  DEPARTMAN {dept_id}:")
                print(f"  {'ÜRÜN ADI':<30} {'KATEGORİ':<20} {'FİYAT':<15} {'TARİH':<20}")
                print("  " + "-" * 80)
                current_dept = dept_id
            
            print(f"  {product['product_name'][:28]:<30} {product['category_name'][:18]:<20} {product['price']:.2f} TL{'':<6} {product['last_updated']}")
        
        print(f"\nToplam {len(products)} departman ürün kaydı bulundu.")
        
    except Exception as e:
        print(f"  [HATA] Departman ürünleri okunurken hata: {e}")
    finally:
        conn.close()


def view_user_discounts():
    """Kullanıcı indirimlerini gösterir"""
    print_separator("KULLANICI İNDİRİMLERİ")
    
    conn = database.get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT ud.id, u.username, ud.discount_percent, ud.used, ud.created_at, ud.used_at
            FROM user_discounts ud
            JOIN users u ON ud.user_id = u.id
            ORDER BY ud.created_at DESC
        """)
        
        discounts = cursor.fetchall()
        
        if not discounts:
            print("  Henüz hiç indirim kaydı bulunmuyor.")
            return
        
        print(f"{'ID':<5} {'KULLANICI':<20} {'İNDİRİM':<15} {'DURUM':<15} {'OLUŞTURULMA':<20} {'KULLANILMA':<20}")
        print("-" * 80)
        
        for discount in discounts:
            status = "KULLANILDI" if discount['used'] else "KULLANILMADI"
            used_at = discount['used_at'] if discount['used_at'] else "-"
            
            print(f"{discount['id']:<5} {discount['username'][:18]:<20} %{discount['discount_percent']:<14} {status:<15} {discount['created_at']:<20} {used_at}")
        
        print(f"\nToplam {len(discounts)} indirim kaydı bulundu.")
        
    except Exception as e:
        print(f"  [HATA] İndirimler okunurken hata: {e}")
    finally:
        conn.close()


def view_game_attempts():
    """Oyun denemelerini gösterir"""
    print_separator("OYUN DENEMELERİ")
    
    conn = database.get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT ga.user_id, u.username, ga.last_attempt
            FROM game_attempts ga
            JOIN users u ON ga.user_id = u.id
            ORDER BY ga.last_attempt DESC
        """)
        
        attempts = cursor.fetchall()
        
        if not attempts:
            print("  Henüz hiç oyun denemesi bulunmuyor.")
            return
        
        print(f"{'KULLANICI ID':<15} {'KULLANICI ADI':<20} {'SON DENEME':<30}")
        print("-" * 80)
        
        for attempt in attempts:
            print(f"{attempt['user_id']:<15} {attempt['username'][:18]:<20} {attempt['last_attempt']}")
        
        print(f"\nToplam {len(attempts)} oyun denemesi bulundu.")
        
    except Exception as e:
        print(f"  [HATA] Oyun denemeleri okunurken hata: {e}")
    finally:
        conn.close()


def view_database_info():
    """Veritabanı hakkında genel bilgi gösterir"""
    print_separator("VERİTABANI BİLGİLERİ")
    
    conn = database.get_connection()
    cursor = conn.cursor()
    
    try:
        # Tablo sayılarını al
        cursor.execute("SELECT COUNT(*) FROM stock")
        stock_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM categories")
        category_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM department_products")
        dept_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM user_discounts")
        discount_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM game_attempts")
        game_count = cursor.fetchone()[0]
        
        print(f"  Stok Ürünleri:     {stock_count}")
        print(f"  Kategoriler:       {category_count}")
        print(f"  Kullanıcılar:      {user_count}")
        print(f"  Departman Ürünleri: {dept_count}")
        print(f"  İndirimler:        {discount_count}")
        print(f"  Oyun Denemeleri:   {game_count}")
        
    except Exception as e:
        print(f"  [HATA] Veritabanı bilgileri okunurken hata: {e}")
    finally:
        conn.close()


def main():
    """Ana program"""
    print("\n" + "=" * 80)
    print("  VERİTABANI GÖRÜNTÜLEME ARACI")
    print("=" * 80)
    
    # Veritabanını başlat
    try:
        database.init_db()
        print("\n[BAŞARILI] Veritabanı bağlantısı kuruldu.\n")
    except Exception as e:
        print(f"\n[HATA] Veritabanı başlatılamadı: {e}")
        return
    
    while True:
        print("\nGörüntülemek istediğiniz bölümü seçin:")
        print("  1. Tüm Stok Ürünleri")
        print("  2. Kategoriler")
        print("  3. Kullanıcılar")
        print("  4. Departman Ürünleri")
        print("  5. Kullanıcı İndirimleri")
        print("  6. Oyun Denemeleri")
        print("  7. Veritabanı Özeti (Tüm Tablolar)")
        print("  8. TÜMÜNÜ GÖSTER")
        print("  q. Çıkış")
        
        choice = input("\nSeçiminiz: ").strip().lower()
        
        if choice in ['q', 'quit', 'exit', 'çık']:
            print("\n[ÇIKIŞ] Program sonlandırılıyor...")
            break
        
        elif choice == "1":
            view_all_stock()
        
        elif choice == "2":
            view_all_categories()
        
        elif choice == "3":
            view_all_users()
        
        elif choice == "4":
            view_department_products()
        
        elif choice == "5":
            view_user_discounts()
        
        elif choice == "6":
            view_game_attempts()
        
        elif choice == "7":
            view_database_info()
        
        elif choice == "8":
            view_database_info()
            view_all_stock()
            view_all_categories()
            view_all_users()
            view_department_products()
            view_user_discounts()
            view_game_attempts()
        
        else:
            print("\n[UYARI] Geçersiz seçim. Lütfen 1-8 arası bir sayı veya 'q' girin.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[ÇIKIŞ] Ctrl+C ile program sonlandırıldı.")
    except Exception as e:
        print(f"\n[BEKLENMEYEN HATA] {e}")

