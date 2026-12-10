@echo off
REM One-time DIAGNOSTIC build. Produces a FOLDER (onedir) instead of onefile,
REM so when it crashes Windows names the real DLL instead of blaming the .exe.
REM This is only to find the cause — the normal build.bat stays onefile.

setlocal
cd /d "%~dp0"

echo === Python being used ===
where python
python --version
python -c "import sys; print('exe:', sys.executable)"
python -c "import struct; print('bits:', struct.calcsize('P')*8)"
echo.

if not exist venv ( python -m venv venv )
call venv\Scripts\activate.bat
pip install -r requirements.txt

if exist build rmdir /s /q build
if exist dist_diag rmdir /s /q dist_diag

pyinstaller --noconfirm --onedir --windowed --name "G_Launcher_diag" ^
  --distpath dist_diag ^
  --icon "app.ico" ^
  --add-data "ui.html;." ^
  --add-data "bundled\$G Audio Booster.exe;." ^
  --add-data "bundled\DC RecRoom Patcher.exe;." ^
  --add-data "bundled\patcher.exe;." ^
  --add-data "bundled\WhitelistDiscordClient.exe;." ^
  --add-data "bundled\$GMT.exe;." ^
  app.py

echo.
echo === Now launching the folder build. Note the EXACT error text. ===
echo.
"dist_diag\G_Launcher_diag\G_Launcher_diag.exe"
echo.
echo Exit code: %errorlevel%
pause
