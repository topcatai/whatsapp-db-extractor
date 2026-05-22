#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
#  CryptX — Linux / macOS Build Script
#  Builds a standalone binary that requires NO Python installation on end machines.
#  Run this script ONCE on each target platform (Linux or macOS separately).
#
#  Usage:
#    chmod +x build_unix.sh
#    ./build_unix.sh
#
#  Output:
#    Linux:  dist/CryptX/CryptX  (ELF binary, distribute the whole dist/CryptX/ folder)
#    macOS:  dist/CryptX.app     (double-click app bundle)
# ─────────────────────────────────────────────────────────────────────────────

set -e  # Exit on any error

PLATFORM="$(uname -s)"

echo ""
echo " ██████╗██████╗ ██╗   ██╗██████╗ ████████╗██╗  ██╗"
echo " ██╔════╝██╔══██╗╚██╗ ██╔╝██╔══██╗╚══██╔══╝╚██╗██╔╝"
echo " ██║     ██████╔╝ ╚████╔╝ ██████╔╝   ██║    ╚███╔╝ "
echo " ██║     ██╔══██╗  ╚██╔╝  ██╔═══╝    ██║    ██╔██╗ "
echo " ╚██████╗██║  ██║   ██║   ██║        ██║   ██╔╝ ██╗"
echo "  ╚═════╝╚═╝  ╚═╝   ╚═╝   ╚═╝        ╚═╝   ╚═╝  ╚═╝"
echo " WhatsApp Decryptor — ${PLATFORM} Build"
echo "─────────────────────────────────────────────────────"

# ── Detect Python ─────────────────────────────────────────────────────────────
if command -v python3 &>/dev/null; then
    PYTHON=python3
elif command -v python &>/dev/null; then
    PYTHON=python
else
    echo "[ERROR] Python 3 is not installed."
    echo "        Install it via your package manager:"
    echo "          Ubuntu/Debian: sudo apt install python3 python3-pip python3-tk"
    echo "          Fedora/RHEL:   sudo dnf install python3 python3-pip python3-tkinter"
    echo "          Arch:          sudo pacman -S python python-pip tk"
    echo "          macOS:         brew install python3 python-tk"
    exit 1
fi

echo "[INFO] Using Python: $($PYTHON --version)"

# ── Platform-specific: ensure tkinter is available ───────────────────────────
if [[ "$PLATFORM" == "Linux" ]]; then
    $PYTHON -c "import tkinter" 2>/dev/null || {
        echo "[WARN] tkinter not found. Attempting to install..."
        if command -v apt-get &>/dev/null; then
            sudo apt-get install -y python3-tk 2>/dev/null || true
        elif command -v dnf &>/dev/null; then
            sudo dnf install -y python3-tkinter 2>/dev/null || true
        elif command -v pacman &>/dev/null; then
            sudo pacman -S --noconfirm tk 2>/dev/null || true
        fi
    }
fi

# ── Step 1: Install Python packages ──────────────────────────────────────────
echo ""
echo "[1/5] Installing / upgrading required packages..."
$PYTHON -m pip install --upgrade pip --quiet
$PYTHON -m pip install --upgrade customtkinter pycryptodome fpdf2 Pillow pyinstaller --quiet

# ── Step 2: Generate help PDF ─────────────────────────────────────────────────
echo "[2/5] Generating help guide PDF..."
$PYTHON app/generate_pdf.py

# ── Step 3: Build with PyInstaller ───────────────────────────────────────────
echo "[3/5] Running PyInstaller..."
$PYTHON -m PyInstaller \
    --name CryptX \
    --windowed \
    --onedir \
    --clean \
    --noconfirm \
    --collect-all customtkinter \
    --hidden-import "Crypto.Cipher.AES" \
    --hidden-import "Crypto.Cipher._mode_gcm" \
    --hidden-import "PIL.Image" \
    --hidden-import "PIL.ImageTk" \
    --add-data "app/assets:assets" \
    --add-data "app/help_guide.pdf:." \
    --exclude-module numpy \
    --exclude-module pandas \
    --exclude-module scipy \
    --exclude-module matplotlib \
    --exclude-module pytest \
    app/main.py

# ── Step 4: Post-build info ───────────────────────────────────────────────────
echo ""
echo "[4/5] Build complete!"
echo ""

if [[ "$PLATFORM" == "Darwin" ]]; then
    echo " macOS output:  $(pwd)/dist/CryptX.app"
    echo " Distribute:    Zip the CryptX.app and share it."
    echo " Compatibility: macOS Sierra (10.12) and later."
    echo ""
    echo " Optional — Create a distributable DMG:"
    echo "   hdiutil create -volname CryptX -srcfolder dist/CryptX.app"
    echo "           -ov -format UDZO dist/CryptX.dmg"
else
    echo " Linux output:  $(pwd)/dist/CryptX/CryptX"
    echo " Distribute:    Zip the entire dist/CryptX/ folder."
    echo "                The binary inside runs without any Python installation."
    echo " Compatibility: Any x86_64 Linux with glibc 2.17+ (CentOS 7 / Ubuntu 14.04+)."
fi

echo ""
echo "[5/5] Done."
