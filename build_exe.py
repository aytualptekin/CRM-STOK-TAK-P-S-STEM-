"""
build_exe.py
Projeyi exe dosyalarına çevirmek için otomatik script
PyInstaller kullanarak tüm Python dosyalarını exe'ye çevirir
"""

import os
import subprocess
import sys

def install_pyinstaller():
    """PyInstaller'ı kurar"""
    print("=" * 60)
    print("PYINSTALLER KURULUMU")
    print("=" * 60)
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("[✓] PyInstaller başarıyla kuruldu!")
        return True
    except Exception as e:
        print(f"[✗] PyInstaller kurulumu başarısız: {e}")
        return False

def build_exe():
    """Tüm Python dosyalarını exe'ye çevirir"""
    print("\n" + "=" * 60)
    print("EXE DOSYALARI OLUŞTURULUYOR")
    print("=" * 60)
    
    # Proje klasörünün yolu
    project_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(project_dir, "templates")
    static_dir = os.path.join(project_dir, "static")
    
    # Exe'lerin oluşturulacağı klasör
    dist_dir = os.path.join(project_dir, "dist")
    
    # Python dosyaları ve exe isimleri
    files_to_build = [
        {
            "script": "server.py",
            "name": "Server",
            "icon": None,
            "console": True
        },
        {
            "script": "client1.py",
            "name": "Client1",
            "icon": None,
            "console": True
        },
        {
            "script": "client2.py",
            "name": "Client2",
            "icon": None,
            "console": True
        },
        {
            "script": "admin.py",
            "name": "Admin",
            "icon": None,
            "console": True
        },
        {
            "script": "web_server.py",
            "name": "WebServer",
            "icon": None,
            "console": True,
            "add_data": [
                (templates_dir, "templates"),
                (static_dir, "static")
            ]
        },
        {
            "script": "tedarik.py",
            "name": "Tedarik",
            "icon": None,
            "console": True
        }
    ]
    
    for file_info in files_to_build:
        script_path = os.path.join(project_dir, file_info["script"])
        
        if not os.path.exists(script_path):
            print(f"[✗] {file_info['script']} bulunamadı, atlanıyor...")
            continue
        
        print(f"\n[İŞLEM] {file_info['name']} oluşturuluyor...")
        
        # PyInstaller komutu
        cmd = [
            "pyinstaller",
            "--onefile",  # Tek dosya olarak
            "--name", file_info["name"],
            "--clean",  # Önceki build'leri temizle
            "--noconfirm",  # Onay isteme
        ]
        
        # Console penceresi
        if file_info.get("console", True):
            cmd.append("--console")
        else:
            cmd.append("--noconsole")
        
        # Icon ekleme
        if file_info.get("icon"):
            cmd.extend(["--icon", file_info["icon"]])
        
        # Templates ve static klasörlerini ekle (web_server için)
        if file_info.get("add_data"):
            for src, dst in file_info["add_data"]:
                if os.path.exists(src):
                    # Windows için ; kullan, Linux/Mac için : kullan
                    if os.name == "nt":  # Windows
                        separator = ";"
                    else:  # Linux/Mac
                        separator = ":"
                    cmd.extend(["--add-data", f"{src}{separator}{dst}"])
        
        # Hidden imports (Flask için gerekli)
        if file_info["script"] == "web_server.py":
            cmd.extend([
                "--hidden-import", "flask",
                "--hidden-import", "werkzeug",
                "--hidden-import", "jinja2",
                "--hidden-import", "markupsafe",
                "--hidden-import", "itsdangerous",
                "--hidden-import", "click",
                "--hidden-import", "blinker",
            ])
        
        # Script dosyası
        cmd.append(script_path)
        
        try:
            result = subprocess.run(cmd, cwd=project_dir, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[✓] {file_info['name']}.exe başarıyla oluşturuldu!")
            else:
                print(f"[✗] {file_info['name']} oluşturulurken hata:")
                print(result.stderr)
        except Exception as e:
            print(f"[✗] {file_info['name']} oluşturulurken hata: {e}")
    
    print("\n" + "=" * 60)
    print("EXE DOSYALARI OLUŞTURMA TAMAMLANDI")
    print("=" * 60)
    print(f"\nExe dosyaları '{dist_dir}' klasöründe bulunabilir.")
    print("\nOluşturulan dosyalar:")
    if os.path.exists(dist_dir):
        for file in os.listdir(dist_dir):
            if file.endswith(".exe"):
                print(f"  - {file}")

if __name__ == "__main__":
    print("=" * 60)
    print("STOK YÖNETİM SİSTEMİ - EXE OLUŞTURUCU")
    print("=" * 60)
    
    # PyInstaller kontrolü
    try:
        import PyInstaller
        print("[✓] PyInstaller zaten kurulu")
    except ImportError:
        print("[!] PyInstaller bulunamadı, kuruluyor...")
        if not install_pyinstaller():
            print("\n[✗] PyInstaller kurulamadı. Lütfen manuel olarak kurun:")
            print("   pip install pyinstaller")
            sys.exit(1)
    
    # Exe oluştur
    build_exe()
    
    print("\n[✓] İşlem tamamlandı!")
    print("\nNot: Exe dosyalarını kullanmak için 'dist' klasöründeki dosyaları kopyalayın.")

