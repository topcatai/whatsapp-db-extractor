@echo off
REM ─────────────────────────────────────────────────────────────────────────────
REM  CryptX — Windows Build Script
REM  Builds a standalone Windows .exe that requires NO installation.
REM  Run this script once on a Windows machine.
REM  Output: FinalApp\dist\CryptX\CryptX.exe
REM ─────────────────────────────────────────────────────────────────────────────

echo.
echo  ██████╗██████╗ ██╗   ██╗██████╗ ████████╗██╗  ██╗
echo  ██╔════╝██╔══██╗╚██╗ ██╔╝██╔══██╗╚══██╔══╝╚██╗██╔╝
echo  ██║     ██████╔╝ ╚████╔╝ ██████╔╝   ██║    ╚███╔╝
echo  ██║     ██╔══██╗  ╚██╔╝  ██╔═══╝    ██║    ██╔██╗
echo  ╚██████╗██║  ██║   ██║   ██║        ██║   ██╔╝ ██╗
echo   ╚═════╝╚═╝  ╚═╝   ╚═╝   ╚═╝        ╚═╝   ╚═╝  ╚═╝
echo  WhatsApp Decryptor — Windows Build
echo ─────────────────────────────────────────────────────

setlocal enabledelayedexpansion

REM Check Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

echo [1/5] Installing / upgrading required packages...
python -m pip install --upgrade pip --quiet
python -m pip install --upgrade customtkinter pycryptodome fpdf2 Pillow pyinstaller --quiet
if errorlevel 1 (
    echo [ERROR] pip install failed. Check your internet connection.
    pause
    exit /b 1
)

echo [2/5] Generating help guide PDF...
python app\generate_pdf.py
if errorlevel 1 (
    echo [ERROR] PDF generation failed.
    pause
    exit /b 1
)

echo [3/5] Converting icon PNG to ICO (for Windows taskbar)...
python -c "from PIL import Image; img=Image.open('app/assets/icon.png'); img.save('app/assets/icon.ico', format='ICO', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])" 2>nul
if errorlevel 1 (
    echo [WARN] ICO conversion failed (non-fatal, PNG icon will be used).
)

echo [4/5] Running PyInstaller to build standalone executable...
python -m PyInstaller --name CryptX --windowed --onedir --clean --noconfirm --collect-all customtkinter --hidden-import "Crypto.Cipher.AES" --hidden-import "Crypto.Cipher._mode_gcm" --hidden-import "PIL.Image" --hidden-import "PIL.ImageTk" --hidden-import "PIL._imagingtk" --add-data "app/assets;assets" --add-data "app/help_guide.pdf;." --icon "app/assets/icon.ico" --exclude-module numpy --exclude-module pandas --exclude-module scipy --exclude-module matplotlib --exclude-module pytest app/main.py
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed. See output above for details.
    pause
    exit /b 1
)

echo [5/5] Build complete!
echo.
echo  Output location: %~dp0dist\CryptX\CryptX.exe
echo.
echo  You can distribute the entire "dist\CryptX\" folder.
echo  The .exe inside it runs without any Python installation.
echo.
pause
