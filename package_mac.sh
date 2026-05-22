#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
#  CryptX — macOS Installer Packaging Script
#  Generates a professional DMG (Disk Image) installer with a drag-and-drop
#  layout, and a standard PKG installer package.
#  Compatible with macOS Sierra (10.12), High Sierra (10.13), and later.
# ─────────────────────────────────────────────────────────────────────────────

set -e

# Define names
APP_NAME="CryptX"
APP_BUNDLE="dist/CryptX.app"
DMG_OUT="dist/CryptX.dmg"
PKG_OUT="dist/CryptX.pkg"

echo ""
echo "  ============================================"
echo "   CryptX macOS Installer Packager"
echo "  ============================================"
echo ""

# Check if running on macOS
if [ "$(uname -s)" != "Darwin" ]; then
    echo "[ERROR] This packaging script must be run on a macOS machine."
    exit 1
fi

# Check if the app bundle exists
if [ ! -d "$APP_BUNDLE" ]; then
    echo "[ERROR] $APP_BUNDLE not found. Run ./build_unix.sh first on a Mac."
    exit 1
fi

# ── Part 1: Build DMG (Disk Image with Drag-and-Drop) ─────────────────────────
echo "[1/2] Building Drag-and-Drop DMG Installer..."

# Create a temporary directory for DMG contents
TEMP_DMG_DIR=$(mktemp -d -t 'cryptx-dmg-XXXXXX')

# Copy the app bundle
echo "Copying app bundle..."
cp -R "$APP_BUNDLE" "$TEMP_DMG_DIR/"

# Create symlink to /Applications
echo "Creating /Applications link..."
ln -s /Applications "$TEMP_DMG_DIR/Applications"

# Create the DMG
echo "Generating DMG image..."
rm -f "$DMG_OUT"
hdiutil create -volname "$APP_NAME" -srcfolder "$TEMP_DMG_DIR" -ov -format UDZO "$DMG_OUT"

# Clean up temp directory
rm -rf "$TEMP_DMG_DIR"

echo "✓ DMG created successfully: $DMG_OUT"
echo ""

# ── Part 2: Build PKG (macOS Installer Package) ────────────────────────────────
echo "[2/2] Building PKG Installer Package..."

# We use pkgbuild to create a standard install wizard
rm -f "$PKG_OUT"
pkgbuild \
    --component "$APP_BUNDLE" \
    --install-location "/Applications" \
    "$PKG_OUT"

echo "✓ PKG created successfully: $PKG_OUT"
echo ""
echo "  ============================================"
echo "   Packaging Complete!"
echo "  ============================================"
echo ""
echo "  Generated Installers:"
echo "    1. DMG : $DMG_OUT (Recommended for drag-and-drop installation)"
echo "    2. PKG : $PKG_OUT (Standard wizard installer)"
echo ""
