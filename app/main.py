"""
main.py — CryptX WhatsApp Decryptor
Main application entry point. Cross-platform desktop GUI using CustomTkinter.
Runs decryption and export on a background thread to keep the UI responsive.
"""

import os
import sys
import queue
import threading
import subprocess
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image

# ── Module imports (relative, works both as script and frozen .exe) ───────────
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from decryptor import decrypt_crypt15, validate_key, InvalidKeyError, DecryptionError, UnsupportedFormatError
from exporter import export_to_csv, ExportError


# ─────────────────────────────────────────────────────────────────────────────
# Constants & Theme
# ─────────────────────────────────────────────────────────────────────────────

APP_NAME    = "CryptX — WhatsApp Decryptor"
APP_VERSION = "1.0.0"

ASSETS_DIR  = os.path.join(_HERE, "assets")
ICON_PATH   = os.path.join(ASSETS_DIR, "icon.png")
PDF_PATH    = os.path.join(_HERE, "help_guide.pdf")

# CustomTkinter appearance
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# Brand colours (used for manual styling)
C_TEAL     = "#00d4aa"
C_BLUE     = "#00aaff"
C_DARK     = "#0d1b2a"
C_SURFACE  = "#162032"
C_SURFACE2 = "#1e2e42"
C_TEXT     = "#e0e8f0"
C_MUTED    = "#6e8299"
C_ERROR    = "#ff5c5c"
C_SUCCESS  = "#00d4aa"
C_WARN     = "#ffaa00"


# ─────────────────────────────────────────────────────────────────────────────
# Helper: open PDF cross-platform
# ─────────────────────────────────────────────────────────────────────────────

def open_pdf(path: str):
    """Opens a PDF file with the default system viewer on Windows, macOS, and Linux."""
    if not os.path.isfile(path):
        messagebox.showerror(
            "Help Guide Not Found",
            f"Could not locate the help guide PDF at:\n{path}\n\n"
            "Please reinstall the application."
        )
        return
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception as e:
        messagebox.showerror("Could Not Open PDF", f"Error opening help guide:\n{e}")


# ─────────────────────────────────────────────────────────────────────────────
# Main Application Window
# ─────────────────────────────────────────────────────────────────────────────

class CryptXApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title(APP_NAME)
        self.geometry("700x660")
        self.minsize(640, 600)
        self.resizable(True, True)
        self.configure(fg_color=C_DARK)

        # Set window icon if available
        if os.path.isfile(ICON_PATH):
            try:
                icon_img = Image.open(ICON_PATH)
                icon_tk  = ctk.CTkImage(icon_img, size=(32, 32))
                # For taskbar icon on Windows
                ico_path = ICON_PATH.replace(".png", ".ico")
                if os.path.isfile(ico_path):
                    self.iconbitmap(ico_path)
            except Exception:
                pass

        # Internal state
        self._worker_thread: threading.Thread = None
        self._progress_queue: queue.Queue = queue.Queue()
        self._tmp_db_path: str = None          # temp decrypted .db path
        self._is_running: bool = False

        self._build_ui()
        self._poll_progress()

    # ─────────────────────────────────────────────────────────────────────────
    # UI Construction
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        """Constructs all UI widgets."""

        # ── Header ───────────────────────────────────────────────────────────
        header_frame = ctk.CTkFrame(self, fg_color=C_SURFACE, corner_radius=0, height=72)
        header_frame.pack(fill="x", side="top")
        header_frame.pack_propagate(False)

        # Load icon for header
        if os.path.isfile(ICON_PATH):
            try:
                icon_img   = Image.open(ICON_PATH)
                header_icon = ctk.CTkImage(icon_img, size=(44, 44))
                icon_lbl   = ctk.CTkLabel(header_frame, image=header_icon, text="")
                icon_lbl.pack(side="left", padx=(18, 10), pady=14)
            except Exception:
                pass

        title_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_frame.pack(side="left", pady=12)

        ctk.CTkLabel(
            title_frame, text="CryptX",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=C_TEAL
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame, text="WhatsApp Decryptor  —  Android Only",
            font=ctk.CTkFont(size=11),
            text_color=C_MUTED
        ).pack(anchor="w")

        # Help button in header (top-right)
        ctk.CTkButton(
            header_frame,
            text="? Help Guide",
            width=110,
            height=32,
            fg_color=C_SURFACE2,
            hover_color="#253a54",
            text_color=C_TEAL,
            border_color=C_TEAL,
            border_width=1,
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=8,
            command=lambda: open_pdf(PDF_PATH)
        ).pack(side="right", padx=18, pady=20)

        # ── Main content area ─────────────────────────────────────────────────
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=(18, 10))

        # ── Input: .crypt15 File ──────────────────────────────────────────────
        ctk.CTkLabel(
            content,
            text="Encrypted File  (.crypt15)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=C_TEXT
        ).pack(anchor="w", pady=(0, 4))

        crypt_row = ctk.CTkFrame(content, fg_color="transparent")
        crypt_row.pack(fill="x", pady=(0, 4))

        self.crypt_var = tk.StringVar()
        self.crypt_entry = ctk.CTkEntry(
            crypt_row,
            textvariable=self.crypt_var,
            placeholder_text="Select your msgstore.db.crypt15 file...",
            height=38,
            font=ctk.CTkFont(size=11),
            fg_color=C_SURFACE,
            border_color=C_SURFACE2,
            text_color=C_TEXT,
            corner_radius=8
        )
        self.crypt_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.crypt_entry.bind("<FocusOut>", self._on_crypt_path_changed)

        ctk.CTkButton(
            crypt_row,
            text="Browse...",
            width=90,
            height=38,
            fg_color=C_SURFACE2,
            hover_color="#253a54",
            text_color=C_TEXT,
            corner_radius=8,
            command=self._browse_crypt_file
        ).pack(side="right")

        self.crypt_hint = ctk.CTkLabel(
            content, text="",
            font=ctk.CTkFont(size=9),
            text_color=C_MUTED
        )
        self.crypt_hint.pack(anchor="w", pady=(0, 10))

        # ── Separator ────────────────────────────────────────────────────────
        ctk.CTkFrame(content, height=1, fg_color=C_SURFACE2).pack(fill="x", pady=4)

        # ── Input: 64-Digit Key ───────────────────────────────────────────────
        key_header = ctk.CTkFrame(content, fg_color="transparent")
        key_header.pack(fill="x", pady=(10, 4))

        ctk.CTkLabel(
            key_header,
            text="64-Digit Decryption Key",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=C_TEXT
        ).pack(side="left")

        self.key_status_lbl = ctk.CTkLabel(
            key_header, text="",
            font=ctk.CTkFont(size=10),
            text_color=C_MUTED
        )
        self.key_status_lbl.pack(side="right")

        key_row = ctk.CTkFrame(content, fg_color="transparent")
        key_row.pack(fill="x", pady=(0, 4))

        self.key_var = tk.StringVar()
        self.key_var.trace_add("write", self._on_key_changed)

        self.key_entry = ctk.CTkEntry(
            key_row,
            textvariable=self.key_var,
            placeholder_text="Paste your 64-character hex key here (e.g. a1f19d92c7de7c12...)",
            height=38,
            font=ctk.CTkFont(family="Courier New", size=10),
            fg_color=C_SURFACE,
            border_color=C_SURFACE2,
            text_color=C_TEXT,
            corner_radius=8,
            show=""   # visible by default
        )
        self.key_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            key_row,
            text="Paste",
            width=90,
            height=38,
            fg_color=C_SURFACE2,
            hover_color="#253a54",
            text_color=C_TEXT,
            corner_radius=8,
            command=self._paste_key
        ).pack(side="right")

        self.key_hint = ctk.CTkLabel(
            content, text="Must be exactly 64 hexadecimal characters (0-9, a-f). No spaces or dashes.",
            font=ctk.CTkFont(size=9),
            text_color=C_MUTED
        )
        self.key_hint.pack(anchor="w", pady=(0, 10))

        # ── Separator ────────────────────────────────────────────────────────
        ctk.CTkFrame(content, height=1, fg_color=C_SURFACE2).pack(fill="x", pady=4)

        # ── Output: CSV File ──────────────────────────────────────────────────
        ctk.CTkLabel(
            content,
            text="Output CSV File",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=C_TEXT
        ).pack(anchor="w", pady=(10, 4))

        out_row = ctk.CTkFrame(content, fg_color="transparent")
        out_row.pack(fill="x", pady=(0, 4))

        self.out_var = tk.StringVar()
        self.out_entry = ctk.CTkEntry(
            out_row,
            textvariable=self.out_var,
            placeholder_text="Output CSV path (auto-filled when you choose the .crypt15 file)...",
            height=38,
            font=ctk.CTkFont(size=11),
            fg_color=C_SURFACE,
            border_color=C_SURFACE2,
            text_color=C_TEXT,
            corner_radius=8
        )
        self.out_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            out_row,
            text="Browse...",
            width=90,
            height=38,
            fg_color=C_SURFACE2,
            hover_color="#253a54",
            text_color=C_TEXT,
            corner_radius=8,
            command=self._browse_output_file
        ).pack(side="right")

        # ── Options row ───────────────────────────────────────────────────────
        opts_row = ctk.CTkFrame(content, fg_color="transparent")
        opts_row.pack(fill="x", pady=(8, 4))

        self.keep_db_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            opts_row,
            text="Keep decrypted .db file after export (for use with SQLite viewers)",
            variable=self.keep_db_var,
            font=ctk.CTkFont(size=10),
            text_color=C_MUTED,
            fg_color=C_TEAL,
            hover_color="#009d7e",
            checkmark_color=C_DARK,
            border_color=C_SURFACE2
        ).pack(side="left")

        # ── Separator ────────────────────────────────────────────────────────
        ctk.CTkFrame(content, height=1, fg_color=C_SURFACE2).pack(fill="x", pady=(10, 0))

        # ── Status & Progress ─────────────────────────────────────────────────
        status_frame = ctk.CTkFrame(content, fg_color=C_SURFACE, corner_radius=10)
        status_frame.pack(fill="x", pady=(12, 4))

        self.status_lbl = ctk.CTkLabel(
            status_frame,
            text="Ready — fill in the fields above and click Extract & Export.",
            font=ctk.CTkFont(size=10),
            text_color=C_MUTED,
            wraplength=580,
            justify="left"
        )
        self.status_lbl.pack(anchor="w", padx=14, pady=(10, 4))

        self.progress_bar = ctk.CTkProgressBar(
            status_frame,
            height=10,
            progress_color=C_TEAL,
            fg_color=C_SURFACE2,
            corner_radius=5
        )
        self.progress_bar.pack(fill="x", padx=14, pady=(0, 12))
        self.progress_bar.set(0)

        # ── Action Button ─────────────────────────────────────────────────────
        self.run_btn = ctk.CTkButton(
            content,
            text="Extract & Export to CSV",
            height=46,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=C_TEAL,
            hover_color="#009d7e",
            text_color=C_DARK,
            corner_radius=10,
            command=self._start_extraction
        )
        self.run_btn.pack(fill="x", pady=(12, 4))

        # ── iOS warning footer ────────────────────────────────────────────────
        ctk.CTkLabel(
            content,
            text="⚠  Android only — iOS backups use iCloud format and are not supported by this tool.",
            font=ctk.CTkFont(size=9),
            text_color=C_WARN
        ).pack(pady=(4, 0))

    # ─────────────────────────────────────────────────────────────────────────
    # UI Callbacks
    # ─────────────────────────────────────────────────────────────────────────

    def _browse_crypt_file(self):
        path = filedialog.askopenfilename(
            title="Select .crypt15 File",
            filetypes=[
                ("WhatsApp Encrypted Backup", "*.crypt15"),
                ("All files", "*.*")
            ]
        )
        if path:
            path = os.path.normpath(path)
            self.crypt_var.set(path)
            self._auto_fill_output(path)
            self.crypt_hint.configure(
                text=f"File size: {os.path.getsize(path) / (1024*1024):.1f} MB",
                text_color=C_MUTED
            )

    def _on_crypt_path_changed(self, event=None):
        path = self.crypt_var.get().strip()
        if path:
            path = os.path.normpath(path)
            self.crypt_var.set(path)
            if os.path.isfile(path):
                self._auto_fill_output(path)

    def _auto_fill_output(self, crypt_path: str):
        """Pre-fills the output CSV path: same folder, same base name + .csv."""
        crypt_path = os.path.normpath(crypt_path)
        folder   = os.path.dirname(crypt_path)
        basename = os.path.splitext(os.path.basename(crypt_path))[0]  # e.g. "msgstore.db"
        basename = os.path.splitext(basename)[0]                       # e.g. "msgstore"
        csv_path = os.path.normpath(os.path.join(folder, f"{basename}_export.csv"))
        self.out_var.set(csv_path)

    def _browse_output_file(self):
        initial_dir  = os.path.dirname(self.out_var.get()) if self.out_var.get() else os.path.expanduser("~")
        initial_file = os.path.basename(self.out_var.get()) if self.out_var.get() else "whatsapp_export.csv"
        path = filedialog.asksaveasfilename(
            title="Save CSV File As",
            initialdir=initial_dir,
            initialfile=initial_file,
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All files", "*.*")]
        )
        if path:
            path = os.path.normpath(path)
            self.out_var.set(path)

    def _paste_key(self):
        """Pastes clipboard content into the key field."""
        try:
            text = self.clipboard_get().strip()
            self.key_var.set(text)
        except tk.TclError:
            pass

    def _on_key_changed(self, *args):
        """Live-validates the key as the user types/pastes."""
        raw = self.key_var.get().strip()
        length = len(raw)

        if length == 0:
            self.key_status_lbl.configure(text="", text_color=C_MUTED)
            self.key_entry.configure(border_color=C_SURFACE2)
        elif length < 64:
            self.key_status_lbl.configure(
                text=f"{length}/64 chars — too short",
                text_color=C_ERROR
            )
            self.key_entry.configure(border_color=C_ERROR)
        elif length > 64:
            self.key_status_lbl.configure(
                text=f"{length}/64 chars — too long",
                text_color=C_ERROR
            )
            self.key_entry.configure(border_color=C_ERROR)
        else:
            # Check hex validity
            try:
                bytes.fromhex(raw)
                self.key_status_lbl.configure(text="64/64 chars ✓", text_color=C_SUCCESS)
                self.key_entry.configure(border_color=C_TEAL)
            except ValueError:
                self.key_status_lbl.configure(
                    text="Invalid characters — hex only (0-9, a-f)",
                    text_color=C_ERROR
                )
                self.key_entry.configure(border_color=C_ERROR)

    # ─────────────────────────────────────────────────────────────────────────
    # Input Validation
    # ─────────────────────────────────────────────────────────────────────────

    def _validate_inputs(self) -> bool:
        """Validates all inputs before starting. Returns True if valid."""
        crypt_path = self.crypt_var.get().strip()
        hex_key    = self.key_var.get().strip()
        out_path   = self.out_var.get().strip()

        # Check crypt file
        if not crypt_path:
            self._set_status("Please select a .crypt15 file.", C_ERROR)
            return False
        if not os.path.isfile(crypt_path):
            self._set_status(f"File not found: {crypt_path}", C_ERROR)
            return False
        if not crypt_path.lower().endswith(".crypt15"):
            resp = messagebox.askyesno(
                "File Extension Warning",
                f"The selected file does not end with '.crypt15':\n{crypt_path}\n\n"
                "CryptX only supports crypt15 format. Continue anyway?"
            )
            if not resp:
                return False

        # Check key — enforce exactly 64 hex chars
        if not hex_key:
            self._set_status("Please enter your 64-digit encryption key.", C_ERROR)
            return False
        if len(hex_key) != 64:
            self._set_status(
                f"Key must be exactly 64 characters. You entered {len(hex_key)}.",
                C_ERROR
            )
            messagebox.showerror(
                "Invalid Key Length",
                f"Your key must be exactly 64 hexadecimal characters.\n\n"
                f"You entered {len(hex_key)} character(s).\n\n"
                f"Check the Help Guide (? button) for instructions on how to get your key."
            )
            return False
        try:
            bytes.fromhex(hex_key)
        except ValueError:
            self._set_status("Key contains invalid characters — only 0-9 and a-f are allowed.", C_ERROR)
            messagebox.showerror(
                "Invalid Key Characters",
                "Your key contains characters that are not valid hexadecimal.\n\n"
                "Only digits 0-9 and letters a-f (or A-F) are allowed.\n"
                "Remove any spaces, dashes, or other separators."
            )
            return False

        # Check output path
        if not out_path:
            self._set_status("Please specify an output CSV file path.", C_ERROR)
            return False
        out_dir = os.path.dirname(out_path)
        if out_dir and not os.path.isdir(out_dir):
            self._set_status(f"Output directory does not exist: {out_dir}", C_ERROR)
            return False

        return True

    # ─────────────────────────────────────────────────────────────────────────
    # Extraction Workflow (background thread)
    # ─────────────────────────────────────────────────────────────────────────

    def _start_extraction(self):
        if self._is_running:
            return

        if not self._validate_inputs():
            return

        crypt_path = self.crypt_var.get().strip()
        hex_key    = self.key_var.get().strip()
        out_path   = self.out_var.get().strip()
        keep_db    = self.keep_db_var.get()

        self._is_running = True
        self.run_btn.configure(
            text="Processing...",
            state="disabled",
            fg_color=C_SURFACE2
        )
        self.progress_bar.set(0)

        self._worker_thread = threading.Thread(
            target=self._worker,
            args=(crypt_path, hex_key, out_path, keep_db),
            daemon=True
        )
        self._worker_thread.start()

    def _worker(self, crypt_path: str, hex_key: str, out_path: str, keep_db: bool):
        """Background worker: runs decryption + export, sends progress via queue."""
        tmp_db = None
        try:
            def progress(msg: str, pct: float):
                self._progress_queue.put(("progress", msg, pct))

            # Step 1: Decrypt
            tmp_db, variant = decrypt_crypt15(crypt_path, hex_key, progress_callback=progress)
            self._tmp_db_path = tmp_db

            # Step 2: Export to CSV
            result = export_to_csv(tmp_db, out_path, progress_callback=progress)

            # Step 3: Optionally keep or delete the temp .db
            if not keep_db and tmp_db and os.path.isfile(tmp_db):
                try:
                    os.remove(tmp_db)
                    tmp_db = None
                except OSError:
                    pass
            elif keep_db and tmp_db:
                # Move the temp .db to the same folder as the CSV with a proper name
                db_dest = os.path.splitext(out_path)[0] + ".db"
                try:
                    import shutil
                    shutil.move(tmp_db, db_dest)
                    tmp_db = None
                    self._progress_queue.put((
                        "info", f"Decrypted database kept at:\n{db_dest}", None
                    ))
                except OSError:
                    pass

            self._progress_queue.put(("done", result, variant))

        except (InvalidKeyError, DecryptionError, UnsupportedFormatError) as e:
            self._progress_queue.put(("error", str(e)))
        except ExportError as e:
            self._progress_queue.put(("error", str(e)))
        except Exception as e:
            self._progress_queue.put(("error", f"Unexpected error: {e}"))
        finally:
            # Clean up temp file if an error occurred and it still exists
            if tmp_db and os.path.isfile(tmp_db):
                try:
                    os.remove(tmp_db)
                except OSError:
                    pass

    # ─────────────────────────────────────────────────────────────────────────
    # Progress Queue Polling (runs on main/UI thread via after())
    # ─────────────────────────────────────────────────────────────────────────

    def _poll_progress(self):
        """Polls the progress queue and updates the UI. Reschedules itself."""
        try:
            while True:
                item = self._progress_queue.get_nowait()
                event = item[0]

                if event == "progress":
                    _, msg, pct = item
                    self._set_status(msg, C_TEXT)
                    self.progress_bar.set(max(0, min(pct, 1.0)))

                elif event == "done":
                    _, result, variant = item
                    rows = result['rows_exported']
                    cols = result['columns']
                    out  = result['output_path']
                    self._set_status(
                        f"✓  Done! Exported {rows:,} rows × {cols} columns to CSV.",
                        C_SUCCESS
                    )
                    self.progress_bar.set(1.0)
                    self._is_running = False
                    self.run_btn.configure(
                        text="Extract & Export to CSV",
                        state="normal",
                        fg_color=C_TEAL
                    )
                    messagebox.showinfo(
                        "Export Complete",
                        f"Successfully exported {rows:,} rows to:\n\n{out}\n\n"
                        f"Source: {variant}\n"
                        f"Columns: {cols}"
                    )

                elif event == "error":
                    _, msg = item
                    self._set_status(f"✗  {msg}", C_ERROR)
                    self.progress_bar.set(0)
                    self._is_running = False
                    self.run_btn.configure(
                        text="Extract & Export to CSV",
                        state="normal",
                        fg_color=C_TEAL
                    )
                    messagebox.showerror("Error", msg)

                elif event == "info":
                    _, msg, _ = item
                    messagebox.showinfo("Info", msg)

        except queue.Empty:
            pass

        # Reschedule — poll every 80ms
        self.after(80, self._poll_progress)

    def _set_status(self, text: str, color: str = C_TEXT):
        self.status_lbl.configure(text=text, text_color=color)


# ─────────────────────────────────────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    app = CryptXApp()
    app.mainloop()


if __name__ == "__main__":
    main()
