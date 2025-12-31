"""
MACRO RECORDER V2 - Automation & Humanization
==============================================
Advanced Features:
- 🔁 Looping (Finite or Infinite)
- 🤖 Humanization (Randomized Delays for Anti-Detect)
- ⏩ Playback Speed Control
- 🎯 Smart Target Window Focus

Controls:
- NUMPAD 1: Start/Stop Recording
- NUMPAD 2: Start/Stop Playback
- NUMPAD 3: Save Macro
- NUMPAD 4: Select Target App
- NUMPAD 5: Load Macro
- NUMPAD 6: Settings (Loop, Speed, Humanize)
- ESC: Exit
"""

import ctypes
from ctypes import wintypes, CFUNCTYPE, POINTER, c_int, byref, c_short, Structure, Union
import time
import json
import os
import threading
import glob
import random
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict

# Windows API Setup
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Structures
class KBDLLHOOKSTRUCT(Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

class MSLLHOOKSTRUCT(Structure):
    _fields_ = [("pt", wintypes.POINT), ("mouseData", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

class MOUSEINPUT(Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

class KEYBDINPUT(Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

class HARDWAREINPUT(Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD),
                ("wParamH", wintypes.WORD)]

class INPUT_UNION(Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]

class INPUT(Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", INPUT_UNION)]

HOOKPROC = CFUNCTYPE(c_int, c_int, wintypes.WPARAM, wintypes.LPARAM)

# API Binding
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
user32.SetWindowsHookExW.argtypes = [c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = c_int
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.restype = wintypes.BOOL
user32.SendInput.argtypes = [wintypes.UINT, POINTER(INPUT), c_int]
user32.SendInput.restype = wintypes.UINT

# Constants
WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MOUSEWHEEL = 0x020A

# Hotkeys
VK_NUMPAD1 = 0x61
VK_NUMPAD2 = 0x62
VK_NUMPAD3 = 0x63
VK_NUMPAD4 = 0x64
VK_NUMPAD5 = 0x65
VK_NUMPAD6 = 0x66
VK_ESCAPE = 0x1B

EXCLUDED = {VK_NUMPAD1, VK_NUMPAD2, VK_NUMPAD3, VK_NUMPAD4, VK_NUMPAD5, VK_NUMPAD6, VK_ESCAPE}

@dataclass
class Event:
    type: str; action: str; name: str; vk: int; scan: int; delay: float
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**d)

class MacroRecorderV2:
    def __init__(self):
        self.events: List[Event] = []
        self.recording = False
        self.playing = False
        self.last_time = 0.0
        self.running = True
        self.kb_hook = None
        self.mouse_hook = None
        self.target_hwnd = None
        self.target_name = "Global (All Windows)"
        self.windows = {}
        
        # V2 Settings
        self.loop_count = 1       # 0 = Infinite
        self.speed_factor = 1.0   # 2.0 = 2x faster
        self.humanize = False     # True = Add random jitter
        
        self._kb_proc = HOOKPROC(self._kb_callback)
        self._mouse_proc = HOOKPROC(self._mouse_callback)
        
        self._print_ui()

    def _print_ui(self):
        os.system('cls' if os.name == 'nt' else 'clear')
        print("="*60)
        print("   🤖 MACRO RECORDER V2 - AUTOMATION & HUMANIZATION")
        print("="*60)
        print(f"   Target: {self.target_name}")
        print("-" * 60)
        print(f"   [1] Record/Stop    [4] Select Target")
        print(f"   [2] Play/Stop      [5] Load Macro")
        print(f"   [3] Save Macro     [6] Settings ⚙️")
        print("-" * 60)
        print(f"   Current Settings:")
        print(f"   🔁 Loops: {'∞ Infinite' if self.loop_count == 0 else self.loop_count}")
        print(f"   ⏩ Speed: {self.speed_factor}x")
        print(f"   🎭 Humanize: {'✅ ON' if self.humanize else '❌ OFF'}")
        print("="*60)
        print("   Ready. Press NUMPAD keys to control.\n")

    def _settings_menu(self):
        print("\n⚙️ SETTINGS MENU:")
        print("   1. Set Loop Count (0 = Infinite)")
        print("   2. Set Speed (e.g. 1.0, 2.0, 0.5)")
        print("   3. Toggle Humanize (Anti-Detect)")
        print("   Any other key to cancel")
        
        self._input_mode = True
        print("\n   Enter choice (1-3) on keyboard console:")
        try:
            choice = input("   >> ")
            if choice == '1':
                val = input("   Enter loop count (0-999): ")
                self.loop_count = int(val)
            elif choice == '2':
                val = input("   Enter speed factor (0.1 - 5.0): ")
                self.speed_factor = float(val)
            elif choice == '3':
                self.humanize = not self.humanize
        except:
            print("   ⚠️ Invalid input")
        
        self._input_mode = False
        self._print_ui()

    def _list_windows(self):
        self.windows = {}
        idx = [1]
        def callback(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    t = buf.value
                    if t and len(t) > 2 and "Default IME" not in t:
                        self.windows[idx[0]] = (hwnd, t[:40])
                        idx[0] += 1
            return True
        user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(callback), 0)

    def _select_target_ui(self):
        print("\n🎯 SELECT TARGET:")
        self._list_windows()
        print("   0. Global (All Windows)")
        for i, (h, t) in self.windows.items():
            print(f"   {i}. {t}")
        print("\n   Press NUM 0-9 to select (Single digit only supported via hooks)")
        self._selecting = True

    def _kb_callback(self, nCode, wParam, lParam):
        if nCode >= 0:
            kb = ctypes.cast(lParam, POINTER(KBDLLHOOKSTRUCT)).contents
            vk = kb.vkCode
            down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
            
            # Block input if in console input mode
            if hasattr(self, '_input_mode') and self._input_mode:
                 return user32.CallNextHookEx(self.kb_hook, nCode, wParam, lParam)

            if hasattr(self, '_selecting') and self._selecting and down:
                if 0x30 <= vk <= 0x39:
                    num = vk - 0x30
                    if num == 0:
                        self.target_name = "Global"
                        self.target_hwnd = None
                    elif num in self.windows:
                        self.target_hwnd = self.windows[num][0]
                        self.target_name = self.windows[num][1]
                    self._selecting = False
                    self._print_ui()
                    return 1
                elif vk == VK_ESCAPE:
                    self._selecting = False
                    self._print_ui()
                    return 1

            if down:
                if vk == VK_NUMPAD1: threading.Thread(target=self._toggle_rec, daemon=True).start()
                elif vk == VK_NUMPAD2: threading.Thread(target=self._toggle_play, daemon=True).start()
                elif vk == VK_NUMPAD3: threading.Thread(target=self._save, daemon=True).start()
                elif vk == VK_NUMPAD4: threading.Thread(target=self._select_target_ui, daemon=True).start()
                elif vk == VK_NUMPAD5: threading.Thread(target=self._load, daemon=True).start()
                elif vk == VK_NUMPAD6: threading.Thread(target=self._settings_menu, daemon=False).start() # Not daemon for input
                elif vk == VK_ESCAPE:
                    if self.recording or self.playing:
                        self.recording = False; self.playing = False
                        self._print_ui()
                    else:
                        self.running = False
                        user32.PostQuitMessage(0)

            if self.recording and vk not in EXCLUDED:
                self._record("kb", "down" if down else "up", vk, kb.scanCode)
        
        return user32.CallNextHookEx(self.kb_hook, nCode, wParam, lParam)

    def _mouse_callback(self, nCode, wParam, lParam):
        if nCode >= 0 and self.recording:
            mouse = ctypes.cast(lParam, POINTER(MSLLHOOKSTRUCT)).contents
            if wParam == WM_LBUTTONDOWN: self._record("mouse", "down", 1, 0, "LClick")
            elif wParam == WM_LBUTTONUP: self._record("mouse", "up", 1, 0, "LClick")
            elif wParam == WM_RBUTTONDOWN: self._record("mouse", "down", 2, 0, "RClick")
            elif wParam == WM_RBUTTONUP: self._record("mouse", "up", 2, 0, "RClick")
            elif wParam == WM_MOUSEWHEEL:
                delta = c_short(mouse.mouseData >> 16).value
                direction = "ScrollUp" if delta > 0 else "ScrollDn"
                amt = abs(delta) // 120
                if amt > 0: self._record("mouse", "scroll", amt, 0, direction)
        return user32.CallNextHookEx(self.mouse_hook, nCode, wParam, lParam)

    def _record(self, type, action, vk, scan, name=None):
        t = time.perf_counter()
        delay = (t - self.last_time) * 1000 if self.last_time > 0 else 0
        self.last_time = t
        if not name: name = str(vk)
        self.events.append(Event(type, action, name, vk, scan, delay))
        print(f"   Ref: {type} {action} {name} ({int(delay)}ms)")

    def _toggle_rec(self):
        if self.playing: return
        if self.recording:
            self.recording = False
            self._print_ui()
        else:
            self.events = []
            self.last_time = 0
            self.recording = True
            print("\n   🔴 RECORDING STARTED...")

    def _toggle_play(self):
        if self.recording: return
        if self.playing:
            self.playing = False
            print("\n   ⏹️ STOPPING PLAYBACK...")
        else:
            if not self.events: print("\n   ⚠️ No events loaded!"); return
            threading.Thread(target=self._play_loop, daemon=True).start()

    def _play_loop(self):
        self.playing = True
        loops = 0
        
        while self.playing:
            if self.loop_count > 0 and loops >= self.loop_count:
                break
            
            loops += 1
            print(f"\n   ▶️ Playing Loop {loops}..." + (" (Infinite)" if self.loop_count == 0 else f"/{self.loop_count}"))
            
            if self.target_hwnd:
                try:
                    user32.ShowWindow(self.target_hwnd, 9)
                    user32.SetForegroundWindow(self.target_hwnd)
                    time.sleep(0.5)
                except: pass

            for i, e in enumerate(self.events):
                if not self.playing: break
                
                # Delay Calculation
                delay = e.delay / self.speed_factor
                
                # Humanization (Jitter)
                if self.humanize and delay > 10:
                    jitter = random.uniform(0.8, 1.2) # +/- 20%
                    delay *= jitter
                
                if delay > 0: time.sleep(delay / 1000)
                
                # Send Input
                inp = INPUT()
                if e.type == "kb":
                    flags = 0x0008
                    if e.action == "up": flags |= 0x0002
                    inp.type = 1
                    inp.u.ki.wVk = 0; inp.u.ki.wScan = e.scan; inp.u.ki.dwFlags = flags
                else:
                    inp.type = 0
                    if e.action == "scroll":
                        d = e.vk * 120
                        if "Dn" in e.name: d = -d
                        inp.u.mi.dwFlags = 0x0800
                        inp.u.mi.mouseData = d & 0xFFFFFFFF
                    else:
                        f = 0
                        if "L" in e.name: f = 0x0004 if e.action == "up" else 0x0002
                        else: f = 0x0010 if e.action == "up" else 0x0008
                        inp.u.mi.dwFlags = f
                
                user32.SendInput(1, byref(inp), ctypes.sizeof(INPUT))
        
        self.playing = False
        self._print_ui()
        print("\n   ✅ Playback Finished")

    def _save(self):
        if not self.events: return
        fn = f"macro_v2_{datetime.now().strftime('%H%M%S')}.json"
        with open(fn, 'w') as f: json.dump([e.to_dict() for e in self.events], f)
        print(f"\n   💾 Saved: {fn}")
        time.sleep(1); self._print_ui()

    def _load(self):
        fs = glob.glob("macro_*.json")
        if not fs: print("\n   ⚠️ No files!"); return
        latest = max(fs, key=os.path.getctime)
        with open(latest) as f: 
            data = json.load(f)
            # Support V1/V2 formats
            evs = data['events'] if isinstance(data, dict) else data
            self.events = [Event.from_dict(d) for d in evs]
        self._print_ui()
        print(f"\n   📂 Loaded: {latest} ({len(self.events)} events)")

    def run(self):
        h = kernel32.GetModuleHandleW(None)
        self.kb_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._kb_proc, h, 0)
        self.mouse_hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._mouse_proc, h, 0)
        msg = wintypes.MSG()
        while self.running:
            if user32.GetMessageW(byref(msg), None, 0, 0) <= 0: break
            user32.TranslateMessage(byref(msg))
            user32.DispatchMessageW(byref(msg))
        if self.kb_hook: user32.UnhookWindowsHookEx(self.kb_hook)
        if self.mouse_hook: user32.UnhookWindowsHookEx(self.mouse_hook)

if __name__ == "__main__":
    if not ctypes.windll.shell32.IsUserAnAdmin(): print("⚠️ Run as Administrator!")
    MacroRecorderV2().run()
