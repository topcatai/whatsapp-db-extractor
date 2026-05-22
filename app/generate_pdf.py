"""
generate_pdf.py - CryptX WhatsApp Decryptor
Generates the bundled help guide PDF using fpdf2 (fully offline, no internet).
Uses only latin-1 safe characters and Helvetica built-in font.
Run this once during the build process to produce help_guide.pdf.
"""

import os
from fpdf import FPDF, XPos, YPos


class HelpGuidePDF(FPDF):
    """Custom PDF class for the CryptX Help Guide."""

    BRAND_DARK   = (13,  27,  42)
    BRAND_TEAL   = (0,  212, 170)
    BRAND_BLUE   = (0,  170, 255)
    TEXT_DARK    = (30,  30,  50)
    TEXT_LIGHT   = (100, 110, 130)
    SECTION_BG   = (240, 245, 252)
    WARN_BG      = (255, 245, 230)
    WARN_BORDER  = (230, 140,   0)

    def header(self):
        self.set_fill_color(*self.BRAND_DARK)
        self.rect(0, 0, 210, 18, 'F')
        self.set_y(4)
        self.set_font('Helvetica', 'B', 11)
        self.set_text_color(0, 212, 170)
        self.cell(0, 10, 'CryptX - WhatsApp Decryptor', align='L',
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font('Helvetica', '', 7)
        self.set_y(10)
        self.set_text_color(*self.TEXT_LIGHT)
        self.cell(0, 5, 'How to Get Your 64-Digit Encryption Key', align='L')
        self.ln(14)
        self.set_text_color(*self.TEXT_DARK)

    def footer(self):
        self.set_y(-14)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(*self.TEXT_LIGHT)
        self.cell(0, 10, f'CryptX Help Guide - Page {self.page_no()}', align='C')

    def section_heading(self, title):
        self.ln(4)
        self.set_fill_color(*self.BRAND_TEAL)
        self.rect(self.l_margin, self.get_y(), 3, 8, 'F')
        self.set_x(self.l_margin + 5)
        self.set_font('Helvetica', 'B', 12)
        self.set_text_color(*self.BRAND_DARK)
        self.cell(0, 8, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)
        self.set_text_color(*self.TEXT_DARK)

    def step_box(self, step_num, title, body):
        self.set_fill_color(*self.BRAND_TEAL)
        self.set_x(self.l_margin)
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(255, 255, 255)
        self.cell(8, 8, str(step_num), border=0, align='C', fill=True,
                  new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(*self.BRAND_DARK)
        self.cell(0, 8, f'  {title}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        if body:
            self.set_x(self.l_margin + 10)
            self.set_font('Helvetica', '', 9)
            self.set_text_color(*self.TEXT_DARK)
            self.multi_cell(0, 5.5, body, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)

    def warning_box(self, title, body):
        self.ln(3)
        x, y = self.l_margin, self.get_y()
        self.set_fill_color(*self.WARN_BG)
        self.set_draw_color(*self.WARN_BORDER)
        self.set_line_width(0.5)
        # Estimate box height from body length
        self.rect(x, y, 190 - x + self.l_margin, 30, 'FD')
        self.set_xy(x + 3, y + 3)
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(*self.WARN_BORDER)
        self.cell(0, 5, f'WARNING: {title}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_x(x + 3)
        self.set_font('Helvetica', '', 8.5)
        self.set_text_color(*self.TEXT_DARK)
        self.multi_cell(180, 4.5, body, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)
        self.set_text_color(*self.TEXT_DARK)

    def info_box(self, title, body):
        self.ln(3)
        x, y = self.l_margin, self.get_y()
        self.set_fill_color(230, 252, 248)
        self.set_draw_color(*self.BRAND_TEAL)
        self.set_line_width(0.5)
        self.rect(x, y, 190 - x + self.l_margin, 28, 'FD')
        self.set_xy(x + 3, y + 3)
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(0, 140, 110)
        self.cell(0, 5, f'INFO: {title}', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_x(x + 3)
        self.set_font('Helvetica', '', 8.5)
        self.set_text_color(*self.TEXT_DARK)
        self.multi_cell(180, 4.5, body, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)
        self.set_text_color(*self.TEXT_DARK)

    def body_text(self, text):
        self.set_font('Helvetica', '', 9.5)
        self.set_text_color(*self.TEXT_DARK)
        self.multi_cell(0, 5.5, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)

    def sub_heading(self, text):
        self.set_font('Helvetica', 'B', 10)
        self.set_text_color(*self.BRAND_DARK)
        self.cell(0, 7, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def generate_help_pdf(output_path):
    """Generates the CryptX help guide PDF to the given output path."""

    pdf = HelpGuidePDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(15, 22, 15)

    # -------------------------------------------------------------------------
    # PAGE 1 - Title + Overview
    # -------------------------------------------------------------------------
    pdf.add_page()

    pdf.set_font('Helvetica', 'B', 22)
    pdf.set_text_color(*HelpGuidePDF.BRAND_DARK)
    pdf.cell(0, 12, 'How to Get Your 64-Digit Key', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font('Helvetica', '', 12)
    pdf.set_text_color(*HelpGuidePDF.TEXT_LIGHT)
    pdf.cell(0, 7, 'A step-by-step guide for Android users', new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(4)

    pdf.set_draw_color(*HelpGuidePDF.BRAND_TEAL)
    pdf.set_line_width(0.8)
    pdf.line(pdf.l_margin, pdf.get_y(), 210 - pdf.r_margin, pdf.get_y())
    pdf.ln(6)

    pdf.section_heading('What is a .crypt15 File?')
    pdf.body_text(
        'When WhatsApp (or WhatsApp Business) creates a local backup on your Android device, '
        'it saves the backup as a .crypt15 file. This file contains your complete message history, '
        'but it is encrypted using a unique 256-bit AES key that only you control.\n\n'
        'CryptX needs two things to unlock your data:\n'
        '  1. The .crypt15 file itself (found in your phone\'s internal storage).\n'
        '  2. Your 64-digit hexadecimal encryption key (generated inside the WhatsApp app).\n\n'
        'Without the correct key, the file cannot be decrypted - not even by WhatsApp itself.'
    )

    pdf.info_box(
        'Where is the .crypt15 file on my phone?',
        'Android internal storage paths:\n'
        '  WhatsApp:          Android/media/com.whatsapp/WhatsApp/Databases/msgstore.db.crypt15\n'
        '  WhatsApp Business: Android/media/com.whatsapp.w4b/WhatsApp Business/Databases/msgstore.db.crypt15\n\n'
        'Connect your phone via USB (File Transfer / MTP mode) or use a file manager app to copy this file.'
    )

    # -------------------------------------------------------------------------
    # PAGE 2 - Android WhatsApp steps
    # -------------------------------------------------------------------------
    pdf.add_page()

    pdf.section_heading('Android - WhatsApp (Standard)')
    pdf.body_text(
        'Follow these steps on your Android phone inside the WhatsApp app to generate your 64-digit key:'
    )

    pdf.step_box(1, 'Open WhatsApp on your Android phone.',
        'Make sure you are using WhatsApp version 2.21.16 or later. '
        'Update via the Google Play Store if needed.')

    pdf.step_box(2, 'Go to Settings.',
        'Tap the three-dot menu (...) in the top-right corner and select "Settings".')

    pdf.step_box(3, 'Navigate to Chats -> Chat Backup.',
        'Inside Settings, tap "Chats", then tap "Chat backup".')

    pdf.step_box(4, 'Tap "End-to-end Encrypted Backup".',
        'You will see an option labelled "End-to-end encrypted backup". Tap it.')

    pdf.step_box(5, 'Tap "Turn On" and choose "Use 64-digit encryption key".',
        'On the next screen, select "Use 64-digit encryption key" (not a password). '
        'WhatsApp will generate a unique 64-character hexadecimal key on screen.')

    pdf.step_box(6, 'Record your 64-digit key carefully.',
        'Write down or securely copy all 64 characters. The key looks like:\n'
        '  a1f19d92c7de7c12 2488a21d86d3f6b6 7b64120441abfe24 7d67205c54610647\n\n'
        'CryptX requires all 64 characters with no spaces or dashes.')

    pdf.step_box(7, 'Complete the backup.',
        'Follow the prompts to finish creating the encrypted backup. '
        'The .crypt15 file is now ready in your phone storage (see path on page 1).')

    pdf.warning_box(
        'Keep your key safe!',
        'WhatsApp CANNOT recover your key if you lose it. '
        'Store it in a password manager or write it down in a safe place. '
        'Without it, the encrypted backup file is permanently unreadable.'
    )

    # -------------------------------------------------------------------------
    # PAGE 3 - WhatsApp Business + iOS note
    # -------------------------------------------------------------------------
    pdf.add_page()

    pdf.section_heading('Android - WhatsApp Business')
    pdf.body_text('The steps for WhatsApp Business are nearly identical:')

    pdf.step_box(1, 'Open WhatsApp Business on your Android phone.', '')
    pdf.step_box(2, 'Tap the three-dot menu -> Settings.', '')
    pdf.step_box(3, 'Go to Chats -> Chat Backup -> End-to-end Encrypted Backup.',
        'The navigation path is the same as standard WhatsApp.')
    pdf.step_box(4, 'Select "Use 64-digit encryption key" and record all 64 characters.',
        'The key for WhatsApp Business is SEPARATE from your standard WhatsApp key. '
        'Each app generates its own independent key.')
    pdf.step_box(5, 'Complete the backup.',
        'The backup file will be saved at:\n'
        '  Android/media/com.whatsapp.w4b/WhatsApp Business/Databases/msgstore.db.crypt15')

    pdf.ln(4)
    pdf.section_heading('iOS (iPhone) - Not Supported')

    pdf.warning_box(
        'CryptX does not support iOS backups.',
        'WhatsApp on iPhone does NOT use the .crypt15 format. iOS backups are stored in iCloud '
        'using a completely different proprietary format managed by Apple and WhatsApp servers. '
        'There is no .crypt15 file on an iPhone and no 64-digit key to generate.\n\n'
        'CryptX is an Android-only tool. For iPhone data export, you would need a dedicated '
        'iOS backup extraction tool that works with iCloud archives.'
    )

    # -------------------------------------------------------------------------
    # PAGE 4 - Troubleshooting
    # -------------------------------------------------------------------------
    pdf.add_page()

    pdf.section_heading('Troubleshooting Common Errors')

    pdf.sub_heading('"Key must be exactly 64 characters"')
    pdf.body_text(
        'You entered fewer or more than 64 hex characters. Count the digits carefully. '
        'The key has NO spaces, dashes, or newlines - only 0-9 and a-f characters.'
    )

    pdf.sub_heading('"GCM authentication failed - key may be incorrect"')
    pdf.body_text(
        'The key you entered does not match the key used to create this backup. This happens if:\n'
        '  - You entered the key for a different app (e.g. used the WhatsApp Business key\n'
        '    on a standard WhatsApp backup, or vice versa).\n'
        '  - You made a transcription error when writing down the key.\n'
        '  - The .crypt15 file and the key were not created together in the same session.\n\n'
        'Solution: Re-generate the key on your phone, create a fresh backup, then try again.'
    )

    pdf.sub_heading('"File not found" or file cannot be opened')
    pdf.body_text(
        'Check that you have correctly transferred the .crypt15 file from your phone to your computer. '
        'Use USB File Transfer (MTP) mode on your Android device, or a file manager app like '
        'Solid Explorer to copy the file manually.\n\n'
        'Make sure you are selecting the file ending in .crypt15, not .crypt12 or .crypt14 '
        '(older formats that use a different key type and are not supported).'
    )

    pdf.sub_heading('"Message table not found in database"')
    pdf.body_text(
        'The decrypted file does not contain the expected WhatsApp database structure. '
        'This can occur if the .crypt15 file is a contacts backup or settings backup '
        'rather than a message database backup. '
        'Make sure you are using the file named exactly: msgstore.db.crypt15'
    )

    pdf.info_box(
        'Need the right file name?',
        'The message database backup is always named:  msgstore.db.crypt15\n'
        'Other .crypt15 files in the same folder (e.g. wa.db.crypt15) contain contacts or settings, '
        'not messages. CryptX is designed for msgstore.db.crypt15 only.'
    )

    pdf.ln(4)
    pdf.set_font('Helvetica', 'I', 8.5)
    pdf.set_text_color(*HelpGuidePDF.TEXT_LIGHT)
    pdf.cell(0, 6,
        'CryptX is an independent tool and is not affiliated with WhatsApp or Meta Platforms, Inc.',
        align='C')

    pdf.output(output_path)
    print(f'Help guide PDF generated: {output_path}')


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'help_guide.pdf')
    generate_help_pdf(out)
