@echo off
REM BASLAT.bat
REM Tüm programları tek tıkla başlatmak için

echo ============================================================
echo STOK YONETIM SISTEMI BASLATILIYOR...
echo ============================================================
echo.

REM Server'ı başlat
echo [1/3] Server baslatiliyor...
start "Server" Server.exe
timeout /t 3 /nobreak >nul

REM Client'ı başlat
echo [2/3] Client baslatiliyor...
start "Client1" Client1.exe
timeout /t 2 /nobreak >nul

REM Web Server'ı başlat
echo [3/3] Web Server baslatiliyor...
start "WebServer" WebServer.exe
timeout /t 2 /nobreak >nul

echo.
echo ============================================================
echo Tum programlar baslatildi!
echo.
echo 3 pencere acik olmali:
echo   - Server
echo   - Client1
echo   - WebServer
echo.
echo Tarayicida http://localhost:5000 adresini acin
echo ============================================================
echo.
pause


