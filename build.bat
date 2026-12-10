@echo off
REM Builds G_Launcher.exe (onefile, windowed) with the bundled apps baked in.
REM Run from this folder, on Windows, with Python 3.12 installed.

setlocal
cd /d "%~dp0"

if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat

pip install -r requirements.txt

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

pyinstaller --noconfirm --onefile --windowed --name "G_Launcher" ^
  --icon "app.ico" ^
  --add-data "ui.html;." ^
  --add-data "bundled\$G Audio Booster.exe;." ^
  --add-data "bundled\DC RecRoom Patcher.exe;." ^
  --add-data "bundled\patcher.exe;." ^
  --add-data "bundled\WhitelistDiscordClient.exe;." ^
  --add-data "bundled\$GMT.exe;." ^
  app.py

echo.
echo Build output: dist\G_Launcher.exe
echo To ship this as an auto-update, bump __version__ in app.py BEFORE building,
echo then create a GitHub Release on bestpatcher/g-launcher tagged to match
echo (e.g. v2.2.0) and upload dist\G_Launcher.exe as a release asset.
echo See README.md for the one-time server setup.
pause
