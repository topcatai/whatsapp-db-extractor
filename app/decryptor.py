"""
decryptor.py - CryptX WhatsApp Decryptor
Decrypts WhatsApp .crypt15 backup files using the correct algorithm,
reverse-engineered from the Whatsapp-Chat-Exporter / wa-crypt-tools library.

Key facts about crypt15 format:
  - The 64-digit hex key is NOT used directly as the AES key.
    It goes through a double HMAC-SHA256 derivation first.
  - The decrypted payload is ZLIB-compressed, not raw SQLite.
  - The GCM auth tag is 16 bytes at offset [-32:-16] (not the final 16 bytes).
  - db_offset = database[0] + 2  (first byte of file as int, plus 2)
  - IV = database[8:24]
"""

import os
import hmac
import zlib
import tempfile
from hashlib import sha256
from Crypto.Cipher import AES


# ─────────────────────────────────────────────────────────────────────────────
# Exceptions
# ─────────────────────────────────────────────────────────────────────────────

class DecryptionError(Exception):
    """Raised when decryption fails."""
    pass

class InvalidKeyError(DecryptionError):
    """Raised when the provided key is invalid."""
    pass

class UnsupportedFormatError(DecryptionError):
    """Raised when the file is not a valid crypt15 backup."""
    pass


# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────

# The GCM tag is 16 bytes, but sits inside a 32-byte footer.
# Tag location: ciphertext[-32:-16]
FOOTER_SIZE = 32

# Minimum sane file size
CRYPT15_MIN_SIZE = 131


# ─────────────────────────────────────────────────────────────────────────────
# Key Validation
# ─────────────────────────────────────────────────────────────────────────────

def validate_key(hex_key: str) -> bytes:
    """
    Validates and converts a 64-character hex key string to 32 bytes.
    Must be EXACTLY 64 hex characters — no more, no less.

    Returns:
        bytes: 32-byte raw key material (before derivation)

    Raises:
        InvalidKeyError: if the key is invalid
    """
    if not hex_key:
        raise InvalidKeyError("Key cannot be empty.")

    hex_key = hex_key.strip()

    if len(hex_key) != 64:
        raise InvalidKeyError(
            f"Key must be exactly 64 hex characters. "
            f"You provided {len(hex_key)} character(s)."
        )

    try:
        return bytes.fromhex(hex_key)
    except ValueError:
        raise InvalidKeyError(
            "Key contains invalid characters. "
            "Only hex digits (0-9, a-f, A-F) are allowed — "
            "no spaces, dashes, or other separators."
        )


# ─────────────────────────────────────────────────────────────────────────────
# Key Derivation
# ─────────────────────────────────────────────────────────────────────────────

def _derive_main_key(key_stream: bytes) -> bytes:
    """
    Derives the actual AES encryption key from the raw 32-byte key material
    using a double HMAC-SHA256 derivation (matching WhatsApp's implementation).

    Step 1: HMAC-SHA256(key=b'\\x00'*32, msg=key_stream)
    Step 2: HMAC-SHA256(key=step1_result, msg=b"backup encryption\\x01")

    Args:
        key_stream: 32-byte raw key material from the 64-digit hex key

    Returns:
        32-byte derived AES key
    """
    intermediate = hmac.new(b'\x00' * 32, key_stream, sha256).digest()
    main_key     = hmac.new(intermediate, b"backup encryption\x01", sha256).digest()
    return main_key


# ─────────────────────────────────────────────────────────────────────────────
# App Variant Detection
# ─────────────────────────────────────────────────────────────────────────────

def detect_whatsapp_variant(data: bytes) -> str:
    """Detects whether the backup is from WhatsApp or WhatsApp Business."""
    header_region = data[:200]
    if b'com.whatsapp.w4b' in header_region:
        return 'WhatsApp Business'
    elif b'com.whatsapp' in header_region:
        return 'WhatsApp'
    return 'Unknown (WhatsApp variant)'


# ─────────────────────────────────────────────────────────────────────────────
# Core Decryption
# ─────────────────────────────────────────────────────────────────────────────

def _decrypt_crypt15_bytes(data: bytes, main_key: bytes) -> bytes:
    """
    Decrypts the raw bytes of a crypt15 file using the derived AES key.

    crypt15 structure:
      byte  0        : header length hint (= db_offset - 2)
      bytes 1        : (part of protobuf length varint)
      bytes 2..N     : protobuf header (N = data[0] + 2)
      bytes 8..23    : IV / nonce (16 bytes, embedded in protobuf header)
      bytes N..EOF-32: AES-GCM encrypted + zlib-compressed SQLite
      bytes EOF-32..EOF-16: GCM authentication tag (16 bytes)
      bytes EOF-16..EOF   : (trailing footer, not part of ciphertext)

    Args:
        data:     raw bytes of the entire .crypt15 file
        main_key: 32-byte derived AES key (from _derive_main_key)

    Returns:
        Decrypted, decompressed SQLite database bytes

    Raises:
        UnsupportedFormatError: if the file structure is invalid
        DecryptionError: if GCM authentication fails or decompression fails
    """
    if len(data) < CRYPT15_MIN_SIZE:
        raise UnsupportedFormatError(
            f"File is too small ({len(data)} bytes) to be a valid crypt15 backup."
        )

    # Extract IV from the protobuf header (always at bytes 8:24 for message DBs)
    iv = data[8:24]

    # Calculate where encrypted payload begins
    # data[0] is the first raw byte as an integer (e.g. 0x87 = 135)
    db_offset = data[0] + 2   # e.g. 135 + 2 = 137

    if db_offset >= len(data) - FOOTER_SIZE:
        raise UnsupportedFormatError(
            "Calculated database offset is beyond the file size. "
            "This file may be corrupt or in an unsupported format."
        )

    # Split payload into ciphertext and auth tag
    # Tag is at [-32:-16]; last 16 bytes are a trailing footer (ignored)
    db_ciphertext    = data[db_offset:]
    actual_ciphertext = db_ciphertext[:-FOOTER_SIZE]
    auth_tag          = db_ciphertext[-FOOTER_SIZE : -FOOTER_SIZE + 16]

    # AES-GCM decryption with authentication
    try:
        cipher      = AES.new(main_key, AES.MODE_GCM, nonce=iv)
        decrypted   = cipher.decrypt_and_verify(actual_ciphertext, auth_tag)
    except ValueError as e:
        raise DecryptionError(
            "GCM authentication failed — the decryption key is incorrect "
            "or the backup file is corrupt.\n\n"
            "Please double-check your 64-digit key and ensure it matches "
            "the backup file (WhatsApp and WhatsApp Business use separate keys)."
        ) from e

    # The decrypted data is zlib-compressed — decompress to get the SQLite DB
    if len(decrypted) < 2 or decrypted[0] != 0x78:
        raise DecryptionError(
            "Decryption succeeded but the result is not a valid compressed stream. "
            f"First bytes: {decrypted[:4].hex()}. "
            "The backup file may be corrupt."
        )

    try:
        db_bytes = zlib.decompress(decrypted)
    except zlib.error as e:
        raise DecryptionError(
            f"Decompression failed — the backup file may be corrupt: {e}"
        ) from e

    # Final sanity check: must be a valid SQLite database
    if not db_bytes.startswith(b'SQLite format 3\x00'):
        raise DecryptionError(
            "Decryption and decompression succeeded, but the result is not "
            "a valid SQLite database. The backup may be corrupt or unsupported."
        )

    return db_bytes


# ─────────────────────────────────────────────────────────────────────────────
# Public Interface
# ─────────────────────────────────────────────────────────────────────────────

def decrypt_crypt15(
    input_path: str,
    hex_key: str,
    progress_callback=None
) -> tuple:
    """
    Decrypts a WhatsApp .crypt15 file and writes the SQLite database
    to a temporary file.

    Args:
        input_path:        Absolute path to the .crypt15 file
        hex_key:           64-character hex string (the user's key)
        progress_callback: Optional callable(status: str, pct: float)

    Returns:
        Tuple[str, str]: (path to decrypted .db temp file, variant name)

    Raises:
        InvalidKeyError:        on key validation failure
        UnsupportedFormatError: if the file format is not recognised
        DecryptionError:        on AES-GCM auth failure or IO errors
    """
    def _p(msg: str, pct: float):
        if progress_callback:
            progress_callback(msg, pct)

    # Validate key
    _p("Validating 64-digit key...", 0.02)
    key_stream = validate_key(hex_key)

    # Check file
    if not os.path.isfile(input_path):
        raise DecryptionError(f"File not found: {input_path}")

    file_size = os.path.getsize(input_path)
    if file_size < CRYPT15_MIN_SIZE:
        raise UnsupportedFormatError(
            f"File is too small ({file_size} bytes) to be a valid crypt15 backup."
        )

    # Read file
    _p("Reading encrypted backup file...", 0.05)
    try:
        with open(input_path, 'rb') as f:
            data = f.read()
    except OSError as e:
        raise DecryptionError(f"Could not read file: {e}")

    # Detect variant
    variant = detect_whatsapp_variant(data)
    _p(f"Detected: {variant}", 0.10)

    # Derive the actual AES key from the raw key material
    _p("Deriving encryption key (HMAC-SHA256)...", 0.15)
    main_key = _derive_main_key(key_stream)

    # Decrypt
    _p("Decrypting and decompressing database...", 0.20)
    db_bytes = _decrypt_crypt15_bytes(data, main_key)

    _p(f"Decryption successful — {len(db_bytes):,} bytes decompressed.", 0.75)

    # Write to temp file
    _p("Writing decrypted database to temporary file...", 0.80)
    try:
        tmp_fd, tmp_path = tempfile.mkstemp(suffix='.db', prefix='cryptx_msgstore_')
        with os.fdopen(tmp_fd, 'wb') as tmp_f:
            tmp_f.write(db_bytes)
    except OSError as e:
        raise DecryptionError(f"Could not write temporary database file: {e}")

    _p("Database ready for export.", 0.85)
    return tmp_path, variant
