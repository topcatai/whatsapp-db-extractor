"""
exporter.py — CryptX WhatsApp Decryptor
Exports all message data from a decrypted msgstore.db SQLite database to CSV.
Dynamically reads the schema so it works with any WhatsApp version.
Uses chunked fetching for memory-efficient handling of large databases.
"""

import sqlite3
import csv
import os
from datetime import datetime


class ExportError(Exception):
    """Raised when export fails due to schema issues or IO errors."""
    pass


# Timestamp fields that should be converted from milliseconds to human-readable datetime
TIMESTAMP_FIELDS = {'timestamp', 'received_timestamp', 'sort_timestamp'}

# Chunk size for memory-efficient batch reading
FETCH_CHUNK_SIZE = 5000


def convert_timestamp(value) -> str:
    """
    Converts a WhatsApp millisecond Unix timestamp to a human-readable datetime string.
    Returns the original value unchanged if it's not a valid WhatsApp timestamp.
    """
    if not value or not isinstance(value, int):
        return value
    try:
        # WhatsApp timestamps are in milliseconds; valid range ~2010–2050
        if 1_000_000_000_000 < value < 3_000_000_000_000:
            return datetime.fromtimestamp(value / 1000.0).strftime('%Y-%m-%d %H:%M:%S')
    except (OSError, OverflowError, ValueError):
        pass
    return value


def get_table_columns(cursor: sqlite3.Cursor, table_name: str) -> list:
    """
    Returns a list of column names for the given table using PRAGMA.
    Raises ExportError if the table doesn't exist.
    """
    try:
        cursor.execute(f"PRAGMA table_info({table_name});")
        rows = cursor.fetchall()
        if not rows:
            raise ExportError(
                f"Table '{table_name}' not found in the database. "
                "The database may be corrupt or in an unsupported format."
            )
        return [row[1] for row in rows]
    except sqlite3.Error as e:
        raise ExportError(f"Failed to read schema for table '{table_name}': {e}")


def list_all_tables(cursor: sqlite3.Cursor) -> list:
    """Returns a list of all table names in the database."""
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
    return [row[0] for row in cursor.fetchall()]


def export_to_csv(
    db_path: str,
    output_csv_path: str,
    progress_callback=None
) -> dict:
    """
    Exports all message data (with chat JID identifiers) from the decrypted
    SQLite database to a CSV file.

    The CSV contains all columns from the 'message' table, plus a leading
    'chat_identifier_jid' column derived from the linked jid table.

    Timestamps in known timestamp fields are converted to human-readable format.

    Args:
        db_path:           Path to the decrypted msgstore.db file
        output_csv_path:   Full path for the output .csv file
        progress_callback: Optional callable(status: str, pct: float)

    Returns:
        dict with keys: 'rows_exported', 'columns', 'output_path'

    Raises:
        ExportError: on schema issues, query failures, or IO errors
    """

    def _progress(msg: str, pct: float):
        if progress_callback:
            progress_callback(msg, pct)

    if not os.path.isfile(db_path):
        raise ExportError(f"Database file not found: {db_path}")

    # --- Connect to SQLite ---
    _progress("Connecting to decrypted database...", 0.86)
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        # Optimise for read performance
        cursor.execute("PRAGMA journal_mode=OFF;")
        cursor.execute("PRAGMA synchronous=OFF;")
        cursor.execute("PRAGMA cache_size=10000;")
    except sqlite3.Error as e:
        raise ExportError(f"Could not open database: {e}")

    try:
        # --- Discover available tables ---
        _progress("Reading database structure...", 0.87)
        available_tables = list_all_tables(cursor)

        if 'message' not in available_tables:
            raise ExportError(
                "The 'message' table was not found in this database. "
                "Available tables: " + ", ".join(available_tables)
            )

        # --- Dynamically read all columns from the message table ---
        message_columns = get_table_columns(cursor, 'message')

        # Build CSV headers: JID identifier first, then all raw message columns
        headers = ['chat_identifier_jid'] + message_columns

        # --- Determine correct JID join strategy ---
        # Newer WhatsApp versions: chat → jid (separate table, join on jid_row_id)
        # Older versions: chat.raw_string_jid (direct column)
        chat_columns = get_table_columns(cursor, 'chat') if 'chat' in available_tables else []

        if 'jid_row_id' in chat_columns and 'jid' in available_tables:
            # New schema (current WhatsApp versions)
            join_query = """
                SELECT
                    jid.raw_string AS chat_identifier_jid,
                    message.*
                FROM message
                LEFT JOIN chat ON message.chat_row_id = chat._id
                LEFT JOIN jid  ON chat.jid_row_id = jid._id
                ORDER BY message.timestamp ASC;
            """
            _progress("Detected new schema (jid table join)...", 0.88)
        elif 'raw_string_jid' in chat_columns:
            # Legacy schema
            join_query = """
                SELECT
                    chat.raw_string_jid AS chat_identifier_jid,
                    message.*
                FROM message
                LEFT JOIN chat ON message.chat_row_id = chat._id
                ORDER BY message.timestamp ASC;
            """
            _progress("Detected legacy schema (raw_string_jid)...", 0.88)
        else:
            # Fallback: export messages without JID
            join_query = """
                SELECT
                    NULL AS chat_identifier_jid,
                    message.*
                FROM message
                ORDER BY message.timestamp ASC;
            """
            _progress("Warning: Could not resolve chat JID — exporting messages only...", 0.88)

        # --- Count total rows for progress reporting ---
        _progress("Counting records...", 0.89)
        try:
            cursor.execute("SELECT COUNT(*) FROM message;")
            total_rows = cursor.fetchone()[0]
        except sqlite3.Error:
            total_rows = 0  # Non-fatal; we continue without an accurate count

        # --- Execute the main query ---
        _progress(f"Starting export of {total_rows:,} records...", 0.90)
        try:
            cursor.execute(join_query)
        except sqlite3.OperationalError as e:
            raise ExportError(
                f"Failed to execute export query: {e}\n"
                "The database schema may be from an unsupported WhatsApp version."
            )

        # --- Stream to CSV in chunks ---
        output_dir = os.path.dirname(output_csv_path)
        if output_dir and not os.path.isdir(output_dir):
            raise ExportError(f"Output directory does not exist: {output_dir}")

        try:
            with open(output_csv_path, mode='w', newline='', encoding='utf-8-sig') as csv_file:
                # utf-8-sig adds BOM so Excel opens it correctly without encoding issues
                writer = csv.DictWriter(
                    csv_file,
                    fieldnames=headers,
                    extrasaction='ignore'
                )
                writer.writeheader()

                rows_exported = 0
                while True:
                    batch = cursor.fetchmany(FETCH_CHUNK_SIZE)
                    if not batch:
                        break

                    for row in batch:
                        row_dict = dict(row)

                        # Convert timestamp fields to human-readable dates
                        for field in TIMESTAMP_FIELDS:
                            if field in row_dict:
                                row_dict[field] = convert_timestamp(row_dict[field])

                        writer.writerow(row_dict)
                        rows_exported += 1

                    # Report progress
                    if total_rows > 0:
                        pct = 0.90 + (rows_exported / total_rows) * 0.09
                        _progress(
                            f"Exporting... {rows_exported:,} of {total_rows:,} rows",
                            min(pct, 0.99)
                        )
                    else:
                        _progress(f"Exporting... {rows_exported:,} rows written", 0.95)

        except OSError as e:
            raise ExportError(f"Could not write CSV file: {e}")

        _progress(f"Export complete — {rows_exported:,} rows written.", 1.0)

        return {
            'rows_exported': rows_exported,
            'columns': len(headers),
            'output_path': output_csv_path
        }

    finally:
        conn.close()
