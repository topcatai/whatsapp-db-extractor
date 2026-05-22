#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
#  CryptX — Linux Installer Script
#  Installs CryptX to /opt/cryptx and registers it in the applications menu.
#  Compatible with Debian (Ubuntu/Mint), RedHat (Fedora/CentOS), and Arch Linux.
# ─────────────────────────────────────────────────────────────────────────────

set -e

# Define installation paths
INSTALL_DIR="/opt/cryptx"
BIN_LINK="/usr/local/bin/cryptx"
DESKTOP_ENTRY="/usr/share/applications/cryptx.desktop"
ICON_DEST="/usr/share/pixmaps/cryptx.png"

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "[INFO] This script requires administrative privileges. Escalating via sudo..."
    exec sudo "$0" "$@"
fi

# Function to uninstall the application
uninstall_app() {
    echo "  ============================================"
    echo "   Uninstalling CryptX - WhatsApp Decryptor"
    echo "  ============================================"
    echo ""

    if [ -f "$BIN_LINK" ]; then
        echo "Removing terminal symlink..."
        rm -f "$BIN_LINK"
    fi

    if [ -f "/usr/local/bin/cryptx-uninstall" ]; then
        echo "Removing uninstaller symlink..."
        rm -f "/usr/local/bin/cryptx-uninstall"
    fi

    if [ -f "$DESKTOP_ENTRY" ]; then
        echo "Removing desktop menu entry..."
        rm -f "$DESKTOP_ENTRY"
    fi

    if [ -f "$ICON_DEST" ]; then
        echo "Removing icon file..."
        rm -f "$ICON_DEST"
    fi

    if [ -d "$INSTALL_DIR" ]; then
        echo "Removing installation folder /opt/cryptx..."
        rm -rf "$INSTALL_DIR"
    fi

    echo ""
    echo "CryptX has been successfully uninstalled."
    exit 0
}

# Handle uninstall flag
if [ "$1" == "--uninstall" ] || [ "$1" == "-u" ]; then
    uninstall_app
fi

echo "  ============================================"
echo "   Installing CryptX - WhatsApp Decryptor"
echo "  ============================================"
echo ""

# ── Detect the source directory of CryptX files ───────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR=""

if [ -f "$SCRIPT_DIR/CryptX" ] && [ -d "$SCRIPT_DIR/_internal" ]; then
    # Script is inside the built CryptX/ folder
    SRC_DIR="$SCRIPT_DIR"
elif [ -d "$SCRIPT_DIR/CryptX" ] && [ -f "$SCRIPT_DIR/CryptX/CryptX" ]; then
    # Script is next to the CryptX/ folder
    SRC_DIR="$SCRIPT_DIR/CryptX"
elif [ -d "$SCRIPT_DIR/dist/CryptX" ] && [ -f "$SCRIPT_DIR/dist/CryptX/CryptX" ]; then
    # Script is in the FinalApp/ root folder
    SRC_DIR="$SCRIPT_DIR/dist/CryptX"
else
    echo "[ERROR] Could not find CryptX application files."
    echo "        Make sure to build the application first (e.g. running ./build_unix.sh)"
    echo "        or run this script from the directory containing CryptX files."
    exit 1
fi

# ── Install System Dependencies (Tkinter/Tk runtime) ───────────────────────────
echo "[1/4] Checking and installing GUI runtime dependencies..."
# Tk is required by CustomTkinter/Tkinter.
if command -v apt-get &>/dev/null; then
    echo "Detected Debian/Ubuntu-based system."
    echo "Installing python3-tk..."
    apt-get update -qq || true
    apt-get install -y python3-tk
elif command -v dnf &>/dev/null; then
    echo "Detected Fedora/RHEL-based system."
    echo "Installing python3-tkinter..."
    dnf install -y python3-tkinter
elif command -v yum &>/dev/null; then
    echo "Detected CentOS/RHEL-based system."
    echo "Installing python3-tkinter..."
    yum install -y python3-tkinter
elif command -v pacman &>/dev/null; then
    echo "Detected Arch-based system."
    echo "Installing tk..."
    pacman -Sy --noconfirm tk
else
    echo "[WARN] Could not detect package manager. Please ensure 'tk' or 'tkinter' is installed."
fi

# ── Copy Files to /opt/cryptx ───────────────────────────────────────────────
echo "[2/4] Copying files to $INSTALL_DIR..."
# Clean old installation
if [ -d "$INSTALL_DIR" ]; then
    echo "Cleaning previous installation folder..."
    rm -rf "$INSTALL_DIR"
fi

mkdir -p "$INSTALL_DIR"
cp -r "$SRC_DIR"/* "$INSTALL_DIR/"

# Set permissions
chmod -R 755 "$INSTALL_DIR"
chmod +x "$INSTALL_DIR/CryptX"

# ── Create Terminal Symlink ──────────────────────────────────────────────────
echo "[3/4] Creating terminal shortcut..."
rm -f "$BIN_LINK"
ln -s "$INSTALL_DIR/CryptX" "$BIN_LINK"

# ── Create Desktop Menu Entry ─────────────────────────────────────────────────
echo "[4/4] Creating desktop applications menu entry..."

# Copy icon
ICON_SRC="$INSTALL_DIR/_internal/assets/icon.png"
if [ -f "$ICON_SRC" ]; then
    cp "$ICON_SRC" "$ICON_DEST"
    chmod 644 "$ICON_DEST"
else
    echo "[WARN] Icon file not found in assets."
fi

# Write .desktop file
cat <<EOF > "$DESKTOP_ENTRY"
[Desktop Entry]
Type=Application
Name=CryptX - WhatsApp Decryptor
Comment=Decrypt WhatsApp .crypt15 backups and export to CSV
Exec=$BIN_LINK
Icon=cryptx
Terminal=false
Categories=Utility;Database;
Keywords=whatsapp;decrypt;export;sqlite;csv;
EOF

chmod 644 "$DESKTOP_ENTRY"

# Update desktop database if available
if command -v update-desktop-database &>/dev/null; then
    update-desktop-database /usr/share/applications || true
fi

# Create uninstall script
cat <<EOF > "$INSTALL_DIR/uninstall.sh"
#!/usr/bin/env bash
# Uninstaller for CryptX
if [ "\$EUID" -ne 0 ]; then
    echo "[INFO] This script requires administrative privileges. Escalating via sudo..."
    exec sudo "\$0" "\$@"
fi
rm -f "$BIN_LINK"
rm -f "/usr/local/bin/cryptx-uninstall"
rm -f "$DESKTOP_ENTRY"
rm -f "$ICON_DEST"
rm -rf "$INSTALL_DIR"
echo "CryptX has been successfully uninstalled."
EOF

chmod +x "$INSTALL_DIR/uninstall.sh"
rm -f "/usr/local/bin/cryptx-uninstall"
ln -s "$INSTALL_DIR/uninstall.sh" "/usr/local/bin/cryptx-uninstall"

echo ""
echo "  ============================================"
echo "   CryptX Installation Complete!"
echo "  ============================================"
echo ""
echo "  The app is installed to: $INSTALL_DIR"
echo "  You can launch it by:"
echo "    - Searching for 'CryptX' in your Applications Menu"
echo "    - Running 'cryptx' from your terminal"
echo ""
echo "  To uninstall in the future, run:"
echo "    sudo cryptx-uninstall"
echo ""
