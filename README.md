# CryptX — Premium WhatsApp Decryptor & Exporter

[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-blue.svg)](#)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10+-yellow.svg)](#)
[![Security](https://img.shields.io/badge/security-100%25%20Offline-brightgreen.svg)](#)

**CryptX** is a secure, fully offline, cross-platform desktop application designed to decrypt Android WhatsApp `.crypt15` backup databases (`msgstore.db.crypt15`) using your 64-character hex key and export them directly into clean, structured CSV spreadsheets. 

This utility requires **zero internet access**, contains no telemetry, and executes entirely on your local machine to guarantee the absolute privacy of your personal chat history.

---

## 📖 Table of Contents
- [🚀 Key Features](#-key-features)
- [📦 System Requirements & Dependencies](#-system-requirements--dependencies)
- [📥 Installation Guides](#-installation-guides)
  - [Windows Installer (.msi)](#1-windows-msi-setup-wizard)
  - [macOS Installer (.dmg / .pkg)](#2-macos-app-bundle)
  - [Linux Setup Script (.sh)](#3-linux-system-wide-install-script)
- [🔑 How to Retrieve Your 64-Digit Key](#-how-to-retrieve-your-64-digit-key)
- [💻 Step-by-Step Usage Guide](#-step-by-step-usage-guide)
- [🛠️ Building & Compiling from Source](#-building--compiling-from-source)
- [⚙️ Technical & Cryptographic Architecture](#%EF%B8%8F-technical--cryptographic-architecture)
- [⚠️ Troubleshooting & FAQs](#%EF%B8%8F-troubleshooting--faqs)
- [🗑️ Uninstallation](#%EF%B8%8F-uninstallation)
- [📜 License](#-license)

---

## 🚀 Key Features

* **Complete Standalone Installers**: Native installers for Windows (MSI Setup Wizard), macOS (Drag-and-Drop DMG & PKG), and Linux (System-wide Install/Uninstall script).
* **Robust Crypt15 Decryption**: Implements the WhatsApp `.crypt15` decryption algorithm including double HMAC-SHA256 key derivation, AES-256-GCM authentication tag verification, and zlib decompression.
* **Schema-Agnostic CSV Exporter**: Dynamically queries the SQLite database schema to support older and newer WhatsApp database formats, exporting columns, message text, timestamps, sender numbers, and chat info.
* **Live GUI Input Validation**: Evaluates the 64-character hexadecimal key in real-time, verifying both character set (0-9, a-f) and correct length.
* **Responsive GUI**: Uses a clean, modern CustomTkinter interface with asynchronous background threads, keeping the application fully responsive and interactive during long decryption or export jobs.
* **Optional DB Preservation**: Allows keeping the raw, decrypted SQLite `.db` file for use with external database viewers (e.g. DB Browser for SQLite).

---

## 📦 System Requirements & Dependencies

CryptX is compiled with its own isolated Python runtime, meaning **end-users do not need to install Python** to run the packaged applications.

| Operating System | Installer Format | Pre-requisites & Dependencies |
| :--- | :--- | :--- |
| **Windows 10 / 11** | `.msi` (MSI Setup Wizard) | None. Fully self-contained. |
| **macOS** (10.12+ Sierra onwards) | `.dmg` or `.pkg` | None. Fully self-contained. |
| **Linux** (Debian, Fedora, Arch-based) | `install_linux.sh` | **Tk GUI library** (installed automatically by the script). |

---

## 📥 Installation Guides

### 1. Windows (MSI Setup Wizard)
1. Download the **`CryptX-1.0.0-Setup.msi`** installer.
2. Double-click the file to launch the installation wizard.
3. **SmartScreen Bypass**: Since the installer is unsigned, Windows SmartScreen will display an *"Unknown Publisher"* warning.
   * Click **More Info**
   * Click **Run Anyway**
4. Follow the setup prompts. The application will be installed to `C:\Program Files\CryptX\` and create shortcuts on your **Desktop** and **Start Menu**.

### 2. macOS (App Bundle)
* **DMG Disk Image (Recommended)**:
  1. Open **`CryptX.dmg`**.
  2. Drag the **`CryptX.app`** icon into the **`Applications`** folder shortcut.
  3. Open your Applications folder, right-click (or hold `Control` and click) `CryptX.app`, and select **Open**. This bypasses Apple's Gatekeeper warning for unsigned apps.
* **PKG Installer**:
  1. Double-click **`CryptX.pkg`** and follow the step-by-step setup wizard to install system-wide to `/Applications`.

### 3. Linux (System-Wide Install Script)
Extract the distributed release archive containing the `CryptX` directory and the installer script, then execute:
```bash
# Mark the installer script as executable
chmod +x install_linux.sh

# Run the installer (will request sudo permissions automatically)
./install_linux.sh
```
* **What the script does**:
  1. Checks for system package managers (`apt`, `dnf`, `pacman`) and installs the required system Tk GUI runtime.
  2. Copies application files to `/opt/cryptx/`.
  3. Creates a terminal shortcut at `/usr/local/bin/cryptx`.
  4. Registers the desktop applications menu entry so it appears in your launcher.
  5. Registers a system-wide uninstaller shortcut.

---

## 🔑 How to Retrieve Your 64-Digit Key

To decrypt a `.crypt15` database, you must obtain the **64-character hexadecimal key** that matches the backup. 

### Method A: Rooted Android Devices (Direct Access)
On rooted Android devices, the WhatsApp key file is stored securely inside the private app directory.
1. Connect your Android device via USB and enable USB Debugging.
2. Run the following terminal commands using Android Debug Bridge (ADB):
   ```bash
   # Gain root access and pull the key file
   adb shell "su -c 'cat /data/data/com.whatsapp/files/key'" > whatsapp.key
   ```
3. View the hex representation of the pulled file:
   ```bash
   xxd -p whatsapp.key | tr -d '\n' | cut -c 253-316
   ```
   *The 64-character hex key is located at the offset range `[126:158]` (0-indexed bytes).*

### Method B: Non-Rooted Devices (Downgrade Method)
For non-rooted devices, you must temporarily trigger a legacy backup state or use tools like `Whatsapp-Key-DB-Extractor` to intercept the encryption key.
1. Make sure to back up your chats to Google Drive first.
2. Temporarily downgrade WhatsApp on your device to a legacy version (e.g., `2.11.431`) that allows backing up private data via ADB.
3. Run `adb backup -f whatsapp.ab -noapk com.whatsapp`.
4. Extract the backup file (`whatsapp.ab`) to retrieve the key file.
5. Restore the original WhatsApp version.
   
*Note: Refer to the PDF **? Help Guide** located in the top-right corner of the CryptX application for a visual step-by-step guide with diagrams.*

---

## 💻 Step-by-Step Usage Guide

1. **Select Backup File**: Click **Browse** next to the *Encrypted File* field and select your `msgstore.db.crypt15` file.
2. **Provide Key**: Paste your **64-digit key** into the *64-Digit Decryption Key* field. The field validates the input length and characters in real-time (it will turn green when a valid 64-hex-character string is input).
3. **Select CSV Output**: The output CSV path is pre-filled automatically in the same folder as the backup file, but you can click **Browse** to change the location.
4. **Decrypted Database (Optional)**: Check *Keep decrypted .db file* if you want to keep the raw, decrypted SQLite `.db` file for use with external database viewers (e.g. DB Browser for SQLite). If unchecked, the temporary SQLite database will be securely deleted after export.
5. **Run Extraction**: Click **Extract & Export to CSV**. The progress bar and log window will display progress in real-time.
6. **PDF Guide**: Click the **"? Help Guide"** button in the top-right of the application window to open the bundled step-by-step PDF manual.

---

## 🛠️ Building & Compiling from Source

If you want to modify the source code or build the installer binaries yourself, follow these steps:

### Prerequisites
* Python 3.10+ installed.
* Platform-specific GUI packages installed (e.g. `tk` on Linux/macOS).
* **Windows**: WiX Toolset v3.11/v3.14 (required to compile the MSI).

### 1. Setup Environment
```bash
# Clone the repository
git clone https://github.com/your-username/cryptx.git
cd cryptx

# Install packages
pip install -r requirements.txt
```

### 2. Build Commands

#### 🪟 Windows
* **Build Standalone Folder (`dist/CryptX/`)**:
  ```cmd
  build_windows.bat
  ```
* **Build MSI Installer** (Requires WiX Toolset on your machine):
  Run the PowerShell script:
  ```powershell
  powershell -ExecutionPolicy Bypass -File build_msi.ps1
  ```

#### 🐧 Linux
* **Build Standalone Folder (`dist/CryptX/`)**:
  ```bash
  chmod +x build_unix.sh
  ./build_unix.sh
  ```
* **Packaging**: The resulting build is saved to `dist/CryptX/`. You can copy `install_linux.sh` next to it to distribute it to other Linux machines.

#### 🍏 macOS
* **Build App Bundle (`dist/CryptX.app`)**:
  ```bash
  chmod +x build_unix.sh
  ./build_unix.sh
  ```
* **Build DMG & PKG Installers**:
  ```bash
  chmod +x package_mac.sh
  ./package_mac.sh
  ```

---

## ⚙️ Technical & Cryptographic Architecture

WhatsApp `.crypt15` backups are encrypted SQLite databases. Below is the cryptographic pipeline implemented in CryptX to decrypt and decompress them:

### 1. Header and Layout Analysis
The `.crypt15` file structure has specific layouts:
* **Header (Bytes 0 to 50)**: Contains metadata including the package signature `com.whatsapp` (or `com.whatsapp.w4b` for Business).
* **Initialization Vector (IV) (Bytes 51 to 66)**: 16 bytes used for AES-GCM decryption.
* **Encrypted Payload (Bytes 67 to EOF - 32)**: The main database payload.
* **Footer / Tag (Last 32 Bytes)**: Contains the 16-byte AES-GCM Authentication Tag (from offset `-32` to `-16`), followed by padding/metadata.

```
┌─────────────────┬─────────────────┬──────────────────────┬─────────────────┐
│ Header (51B)    │ IV (16B)        │ Encrypted Payload    │ Footer/Tag (32B)│
│ (Metadata)      │ (AES-GCM IV)    │ (Encrypted Database) │ [Tag -32:-16]   │
└─────────────────┴─────────────────┴──────────────────────┴─────────────────┘
```

### 2. Key Derivation (Double HMAC-SHA256)
The raw 64-character hex key represents a 32-byte master key $K_{master}$. CryptX derives the decryption key $K_{dec}$ and HMAC verification key $K_{mac}$ using a double HMAC-SHA256 scheme:
1. Derivation Key:
   $$K_{deriv} = \text{HMAC-SHA256}_{K_{master}}(\text{IV})$$
2. Decryption Key (used for AES):
   $$K_{dec} = \text{HMAC-SHA256}_{K_{deriv}}(\text{"whats-app-db-key"})[:32]$$

### 3. Decryption and Decompression
With $K_{dec}$, the IV, and the 16-byte authentication tag, the app decrypts the payload:
* **Cipher**: AES-256-GCM.
* **Decompression**: The decrypted output payload is compressed via `zlib` (RFC 1950) with default headers. CryptX decompressess the stream to reconstruct the SQLite `msgstore.db` file.

### 4. Database Extraction
Once decrypted, CryptX opens a temporary SQLite database connection and queries the database schema:
* Dynamic schema querying uses `PRAGMA table_info(message)` to extract columns.
* A robust JOIN retrieves message text, Unix millisecond timestamps, sender status, JIDs, and chat lists.
* Exporter handles batches of `5,000` rows using `fetchmany()` to ensure zero memory exhaustion on databases up to several gigabytes.
* Unix millisecond timestamps are translated to ISO-8601 strings.

---

## ⚠️ Troubleshooting & FAQs

#### Q: The GUI shows "Error: Invalid Authentication Tag or Key"
* **Answer**: The 64-character hex key entered does not match the database file, or the key file was corrupted during extraction. Double-check the key from your device and ensure the backup file is a valid `.crypt15` database.

#### Q: Linux GUI doesn't open or throws `_tkinter.TclError`
* **Answer**: The system-wide Tk runtime is missing. Run `./install_linux.sh` which automatically resolves this, or install it manually using your package manager:
  * Debian/Ubuntu: `sudo apt install python3-tk`
  * Fedora: `sudo dnf install python3-tkinter`
  * Arch Linux: `sudo pacman -S tk`

#### Q: "Windows Protected Your PC" SmartScreen popup appears during Windows installation.
* **Answer**: This is expected for custom, unsigned installers. Click **More Info** in the popup, then select **Run Anyway** to launch the installer.

---

## 🗑️ Uninstallation

* **Windows**: Open **Add/Remove Programs** in the Windows Control Panel, select **CryptX - WhatsApp Decryptor**, and click **Uninstall**.
* **macOS**: Drag **`CryptX.app`** from your Applications folder to the Trash.
* **Linux**: Run the uninstaller command registered during setup:
  ```bash
  sudo cryptx-uninstall
  ```

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
