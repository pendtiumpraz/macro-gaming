# 🎮 Shadow Macro Recorder (Low Level)

**Game-Compatible Keyboard & Mouse Recorder for Windows**  
*Undetectable*, *Lightweight*, and *Precise*. No bloatware.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue) ![Windows](https://img.shields.io/badge/Platform-Windows-0078D6) ![License](https://img.shields.io/badge/License-MIT-green)

---

## 🔥 Why This Macro?

Unlike standard macro recorders that use high-level Python libraries (like `pyautogui` or `pynput`) which often get blocked by games or anti-cheat systems, this tool captures input at the **Windows Kernel Level** using `ctypes` and `Windows Hooks (WH_KEYBOARD_LL)`.

### Key Features
*   ✅ **Game Compatible**: Works in DirectX/OpenGL games (Valorant, Genshin, Minecraft, etc).
*   ✅ **Target Window Focus**: Automatically keeps your game in focus during playback.
*   ✅ **Infinite Loop**: Grinds AFK for you 24/7 until stopped.
*   ✅ **Precise Scroll**: Fixed `ScanCode` issue for mouse wheel (works for weapon switching/bunny hop).
*   ✅ **Zero GUI**: Console-based for maximum performance and stealth.

---

## 🚀 Installation

1.  **Clone the Repo**:
    ```bash
    git clone https://github.com/Start-Here-/shadow-macro.git
    cd shadow-macro
    ```

2.  **Install Requirements** (Minimal dependencies!):
    ```bash
    # Actually, NO pip install required for the core script!
    # It uses standard Python libraries only (ctypes, time, json).
    # Just make sure you have Python installed.
    ```

---

## 🎮 How to Use

**⚠️ IMPORTANT:** You MUST run this script as **Administrator** so it can hook into games!

1.  Right-click your terminal (Command Prompt / PowerShell) -> **Run as Administrator**.
2.  Run the script:
    ```bash
    python macro_recorder_lowlevel.py
    ```

3.  **Controls (Numpad):**

| Key | Function | Description |
| :--- | :--- | :--- |
| **NUMPAD 1** | 🔴 **Record / Stop** | Start recording your actions. Press again to stop. |
| **NUMPAD 2** | ▶️ **Play / Stop** | Toggle playback. **Loops infinitely** until pressed again. |
| **NUMPAD 3** | 💾 **Save** | Save macro to a timestamped `.json` file. |
| **NUMPAD 4** | 🎯 **Select Target** | Choose which window to focus (Important for games!). |
| **NUMPAD 5** | 📂 **Load Last** | Quickly load the most recent saved macro. |
| **ESC** | ❌ **Exit** | Close the application completely. |

---

## 🛠️ Advanced: How It Works

This script uses `SetWindowsHookEx` with `WH_KEYBOARD_LL` (13) and `WH_MOUSE_LL` (14) to intercept input events before they reach the target application.

For playback, it uses `SendInput` with **Scan Codes** (Hardware level input) instead of Virtual Keys. This is why it works in games that ignore standard software inputs.

### Special Logic for Scrolling
Windows handles negative values (Scroll Down) poorly in Python's `ctypes`. This script implements a bitwise fix:
```python
# Fix for Scroll Down in Ctypes
inp.u.mi.mouseData = delta & 0xFFFFFFFF
```
This ensures your "Scroll Down" actions (like bunny hopping) register correctly in-game.

---

## ⚠️ Disclaimer

This tool is for educational and automation purposes (e.g., farming in single-player games, repetitive tasks).
*   **Multiplayer Games:** Use at your own risk. While low-level hooks are harder to detect, aggressive anti-cheats (Vanguard, EAC) may still flag automated inputs if used inhumanly perfectly.
*   **Responsibility:** The author is not responsible for any bans or penalties.

---

## 📝 License
MIT License. Feel free to modify and share!
