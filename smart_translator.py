"""
SMART TRANSLATOR BOT (AI-Powered Macro)
=======================================
Flow Otomatis:
1. Copy Text (Ctrl+C)
2. AI Process: Translate English -> Indo
3. Switch App (Alt+Tab)
4. Paste (Ctrl+V)
5. Switch Back (Alt+Tab)
6. Next Page (Right Arrow)
7. Repeat / Stop based on content

Logic:
- Jika clipboard kosong / sama dengan sebelumnya -> STOP (End of file)
- Jika sukses -> Lanjut loop berikutnya
"""

import time
import ctypes
from ctypes import wintypes
import pyperclip
from deep_translator import GoogleTranslator
import threading
import keyboard  # pip install keyboard

# Settings
SOURCE_LANG = 'en'
TARGET_LANG = 'id'
DELAY_BETWEEN_STEPS = 0.5

# State
is_running = False
translator = GoogleTranslator(source=SOURCE_LANG, target=TARGET_LANG)
last_text = ""

def smart_process():
    global last_text, is_running
    
    print("\n🚀 Starting Smart Process Sequence...")
    
    while is_running:
        # 1. COPY (Ctrl + C)
        # Asumsi: Kursor user sudah ada di PDF dan text sudah di-highlight (atau Ctrl+A)
        # Untuk demo ini kita asumsikan user block per halaman manual atau Ctrl+A per page
        # Kita kirim Ctrl+C
        keyboard.send('ctrl+c')
        time.sleep(DELAY_BETWEEN_STEPS)
        
        # 2. READ & THINK (AI Decision)
        current_text = pyperclip.paste()
        
        # Intelligent Check: Apakah text valid?
        if not current_text or current_text.strip() == "":
            print("⚠️ Logic: Clipboard kosong. Mungkin tidak ada text terseleksi.")
            # Decision: Skip atau Stop? Kita coba stop demi keamanan
            is_running = False
            break
            
        if current_text == last_text:
            print("🛑 Logic: Text sama dengan sebelumnya. End of Document detected?")
            is_running = False
            break
            
        print(f"🧠 AI: Translating {len(current_text)} chars...")
        
        try:
            # 3. PROCESS (Translation)
            # Batasi chunk karena Google Translate ada limit per request
            chunks = [current_text[i:i+4500] for i in range(0, len(current_text), 4500)]
            translated_chunks = [translator.translate(chunk) for chunk in chunks]
            translated_text = " ".join(translated_chunks)
            
            # Update Clipboard dengan hasil terjemahan
            pyperclip.copy(translated_text)
            print("✅ Translated! Ready to paste.")
            
        except Exception as e:
            print(f"❌ Error Translating: {e}")
            is_running = False
            break

        last_text = current_text
        
        # 4. PASTE (Switch to Word -> Paste -> Switch Back)
        print("📋 Action: Paste to Document")
        
        keyboard.send('alt+tab')  # Pindah ke Word
        time.sleep(1.0)           # Tunggu window switch
        
        keyboard.send('ctrl+v')   # Paste
        time.sleep(0.5)
        keyboard.send('enter')    # New line
        keyboard.send('enter')    
        
        keyboard.send('alt+tab')  # Balik ke PDF
        time.sleep(1.0)
        
        # 5. NEXT PAGE (Navigation)
        print("➡️ Action: Next Page")
        keyboard.send('right')    # Pindah halaman PDF (Right Arrow)
        time.sleep(0.5)
        
        # 6. WAIT (For next loop)
        time.sleep(1.0)

    print("🏁 Sequence Stopped.")

def start_bot():
    global is_running
    if not is_running:
        is_running = True
        threading.Thread(target=smart_process).start()

def stop_bot():
    global is_running
    is_running = False
    print("\n🛑 Force Stopping...")

print("="*50)
print("   SMART TRANSLATOR BOT (AI Logic)")
print("="*50)
print("1. Buka PDF dan Word berdampingan (atau gunakan Alt+Tab)")
print("2. Di PDF, pastikan mode 'Selection' aktif")
print("   (Bot ini asumsi text sudah ter-highlight atau auto-select)")
print("-" * 50)
print("HOTKEYS:")
print("   F8  : START Automation Loop")
print("   F9  : STOP Automation")
print("   ESC : Exit Program")
print("-" * 50)

keyboard.add_hotkey('F8', start_bot)
keyboard.add_hotkey('F9', stop_bot)
keyboard.wait('esc')
