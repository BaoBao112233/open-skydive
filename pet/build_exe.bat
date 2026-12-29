@echo off
cd /d "%~dp0"
echo Building JarvisPet.exe ...
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name "JarvisPet" ^
  --icon "tray.ico" ^
  --add-data "tray.ico;." ^
  --add-data "quotes.json;." ^
  --add-data "assets;assets" ^
  --add-data "skins;skins" ^
  taskbar_roomba.py
if %errorlevel% neq 0 (
    echo BUILD FAILED!
    exit /b %errorlevel%
)
echo.
echo BUILD SUCCESS: "%~dp0dist\JarvisPet.exe"
