@echo off
REM build_exe.bat
REM Windows için exe oluşturma batch dosyası

echo ============================================================
echo STOK YONETIM SISTEMI - EXE OLUSTURUCU
echo ============================================================
echo.

REM PyInstaller kontrolu
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo PyInstaller bulunamadi, kuruluyor...
    pip install pyinstaller
)

REM Exe olusturma scriptini calistir
python build_exe.py

echo.
echo ============================================================
echo Islem tamamlandi!
echo Exe dosyalari 'dist' klasorunde bulunabilir.
echo ============================================================
pause


