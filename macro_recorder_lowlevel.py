"""
Macro Recorder - Keyboard + Mouse + Target App (Console)
============================================================
Records keyboard and mouse with target app selection.
Fixes: Scroll playback issue using proper Ctypes Union.
Update: INFINITE PLAYBACK LOOP (Until Stop Pressed)

Controls:
- NUMPAD 1: Start/Stop Recording
- NUMPAD 2: Start/Stop Playback (Toggle)
- NUMPAD 3: Save macro
- NUMPAD 4: Select target app
- NUMPAD 5: Load last macro
- ESC: Exit Application

RUN AS ADMINISTRATOR!
"""

import ctypes
from ctypes import wintypes, CFUNCTYPE, POINTER, c_int, byref, c_short, Structure, Union
import time
import json
import os
import threading
import glob
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional

# Windows API
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Constants
WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_MOUSEWHEEL = 0x020A

VK_NUMPAD1 = 0x61
VK_NUMPAD2 = 0x62
VK_NUMPAD3 = 0x63
VK_NUMPAD4 = 0x64
VK_NUMPAD5 = 0x65
VK_ESCAPE = 0x1B
VK_ALT = 0x12
VK_TAB = 0x09
VK_LALT = 0xA4
VK_RALT = 0xA5
VK_LWIN = 0x5B
VK_RWIN = 0x5C

EXCLUDED = {VK_NUMPAD1, VK_NUMPAD2, VK_NUMPAD3, VK_NUMPAD4, VK_NUMPAD5, VK_ESCAPE, 
            VK_ALT, VK_TAB, VK_LALT, VK_RALT, VK_LWIN, VK_RWIN}

VK_NAMES = {
    0x08: 'Bksp', 0x0D: 'Enter', 0x10: 'Shift', 0x11: 'Ctrl', 0x12: 'Alt',
    0x20: 'Space', 0x25: '←', 0x26: '↑', 0x27: '→', 0x28: '↓',
    0x30: '0', 0x31: '1', 0x32: '2', 0x33: '3', 0x34: '4', 0x35: '5',
    0x36: '6', 0x37: '7', 0x38: '8', 0x39: '9',
    0x41: 'A', 0x42: 'B', 0x43: 'C', 0x44: 'D', 0x45: 'E', 0x46: 'F',
    0x47: 'G', 0x48: 'H', 0x49: 'I', 0x4A: 'J', 0x4B: 'K', 0x4C: 'L',
    0x4D: 'M', 0x4E: 'N', 0x4F: 'O', 0x50: 'P', 0x51: 'Q', 0x52: 'R',
    0x53: 'S', 0x54: 'T', 0x55: 'U', 0x56: 'V', 0x57: 'W', 0x58: 'X',
    0x59: 'Y', 0x5A: 'Z',
    0x70: 'F1', 0x71: 'F2', 0x72: 'F3', 0x73: 'F4', 0x74: 'F5', 0x75: 'F6',
    0x76: 'F7', 0x77: 'F8', 0x78: 'F9', 0x79: 'F10', 0x7A: 'F11', 0x7B: 'F12',
}

# WinAPI Structures (Corrected)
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

# API setup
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


@dataclass
class Event:
    type: str
    action: str
    name: str
    vk: int
    scan: int
    delay: float
    
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**d)


class MacroRecorder:
    def __init__(self):
        self.events: List[Event] = []
        self.recording = False
        self.playing = False
        self.last_time = 0.0
        self.running = True
        
        self.kb_hook = None
        self.mouse_hook = None
        self.target_hwnd = None
        self.target_name = "All Windows (Visible)"
        self.windows: Dict[int, tuple] = {}
        
        self._kb_proc = HOOKPROC(self._kb_callback)
        self._mouse_proc = HOOKPROC(self._mouse_callback)
        
        self._print_header()
    
    def _print_header(self):
        print("=" * 60)
        print("   MACRO RECORDER - Keyboard + Mouse + Target App")
        print("=" * 60)
        print("\n📋 HOTKEYS:")
        print("   NUMPAD 1 : Start/Stop Recording")
        print("   NUMPAD 2 : Start/Stop Playback (INFINITE LOOP!)")
        print("   NUMPAD 3 : Save macro")
        print("   NUMPAD 4 : Select target app")
        print("   NUMPAD 5 : Load last macro")
        print("   ESC      : Exit Application")
        print("\n" + "=" * 60)
        print(f"Target: {self.target_name}")
        print("Ready! Press NUMPAD 1 to record...\n")
    
    def _list_windows(self):
        self.windows = {}
        idx = [1]
        def callback(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    if buf.value and len(buf.value) > 2:
                        self.windows[idx[0]] = (hwnd, buf.value[:50])
                        idx[0] += 1
            return True
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows(WNDENUMPROC(callback), 0)
    
    def _select_target(self):
        print("\n" + "=" * 50)
        print("🎯 SELECT TARGET APP FOR PLAYBACK:")
        self._list_windows()
        print("  0. All Windows (Global)")
        for idx, (hwnd, title) in self.windows.items():
            print(f"  {idx}. {title}")
        print("\nEnter number (0-9) via Keypad/Number row:")
        self._selecting = True
    
    def _kb_callback(self, nCode, wParam, lParam):
        if nCode >= 0:
            kb = ctypes.cast(lParam, POINTER(KBDLLHOOKSTRUCT)).contents
            vk = kb.vkCode
            down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
            
            # Selection mode
            if hasattr(self, '_selecting') and self._selecting and down:
                if 0x30 <= vk <= 0x39:  # 0-9
                    num = vk - 0x30
                    if num == 0:
                        self.target_hwnd = None
                        self.target_name = "All Windows"
                    elif num in self.windows:
                        self.target_hwnd = self.windows[num][0]
                        self.target_name = self.windows[num][1][:30]
                    print(f"\n✅ Target set: {self.target_name}")
                    self._selecting = False
                    return 1
                elif vk == VK_ESCAPE:
                     self._selecting = False
                     print("\nCancelled.")
                     return 1
            
            # Hotkeys
            if down:
                if vk == VK_NUMPAD1:
                    threading.Thread(target=self._toggle_recording, daemon=True).start()
                elif vk == VK_NUMPAD2:
                    threading.Thread(target=self._toggle_playback, daemon=True).start()
                elif vk == VK_NUMPAD3:
                    threading.Thread(target=self._save, daemon=True).start()
                elif vk == VK_NUMPAD4:
                    threading.Thread(target=self._select_target, daemon=True).start()
                elif vk == VK_NUMPAD5:
                    threading.Thread(target=self._load, daemon=True).start()
                elif vk == VK_ESCAPE:
                    if self.recording or self.playing:
                        self.recording = False
                        self.playing = False
                        print("\n⏹️ STOPPED ALL")
                    else:
                        print("\n👋 Exiting...")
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
                amount = abs(delta) // 120
                if amount > 0: self._record("mouse", "scroll", amount, 0, direction)
        return user32.CallNextHookEx(self.mouse_hook, nCode, wParam, lParam)
    
    def _record(self, type: str, action: str, vk: int, scan: int, name: str = None):
        nm = time.perf_counter()
        delay = 0 if self.last_time == 0 else (nm - self.last_time) * 1000
        if name is None: name = VK_NAMES.get(vk, f"K{vk}")
        
        event = Event(type, action, name, vk, scan, round(delay, 1))
        self.events.append(event)
        self.last_time = nm
        
        icon = "⬇️" if action == "down" else "⬆️" if action == "up" else "🔃"
        src = "⌨️" if type == "kb" else "🖱️"
        print(f"  {icon} {src} [{name:>10}] | {delay:>7.1f}ms")
    
    def _toggle_recording(self):
        if self.playing: return
        if self.recording:
            self.recording = False
            print(f"\n⏹️ STOPPED! Events: {len(self.events)}")
        else:
            self.events = []
            self.last_time = 0
            self.recording = True
            print("\n🔴 RECORDING...")
    
    def _toggle_playback(self):
        if self.recording: return
        if self.playing:
            self.playing = False
            print("\n⏹️ STOPPING LOOP...")
        else:
            if not self.events:
                print("⚠️ No events!")
                return
            threading.Thread(target=self._playback_loop, daemon=True).start()

    def _playback_loop(self):
        self.playing = True
        print(f"\n▶️ PLAYING (INFINITE LOOP)... Target: {self.target_name}")
        
        if self.target_hwnd:
            try:
                user32.ShowWindow(self.target_hwnd, 9)
                user32.SetForegroundWindow(self.target_hwnd)
                time.sleep(0.5)
            except: pass
        else:
            time.sleep(1)
        
        loop_counter = 0
        while self.playing:
            loop_counter += 1
            print(f"\n🔄 Loop #{loop_counter}")
            
            for e in self.events:
                if not self.playing: break
                if self.target_hwnd:
                    fg = user32.GetForegroundWindow()
                    if fg != self.target_hwnd: user32.SetForegroundWindow(self.target_hwnd)
                
                if e.delay > 0: time.sleep(e.delay / 1000)
                
                inp = INPUT()
                if e.type == "kb":
                    flags = 0x0008  # SCANCODE
                    if e.action == "up": flags |= 0x0002
                    inp.type = 1 # IMPORT_KEYBOARD
                    inp.u.ki.wVk = 0
                    inp.u.ki.wScan = e.scan
                    inp.u.ki.dwFlags = flags
                    inp.u.ki.time = 0
                    inp.u.ki.dwExtraInfo = None
                else:
                    inp.type = 0 # INPUT_MOUSE
                    inp.u.mi.dx = 0
                    inp.u.mi.dy = 0
                    inp.u.mi.time = 0
                    inp.u.mi.dwExtraInfo = None
                    
                    if e.action == "scroll":
                        delta = e.vk * 120
                        if "Dn" in e.name: delta = -delta
                        inp.u.mi.dwFlags = 0x0800 # WHEEL
                        inp.u.mi.mouseData = delta & 0xFFFFFFFF
                    else:
                        if "L" in e.name: flags = 0x0004 if e.action == "up" else 0x0002
                        else: flags = 0x0010 if e.action == "up" else 0x0008
                        inp.u.mi.dwFlags = flags
                        inp.u.mi.mouseData = 0
                
                user32.SendInput(1, byref(inp), ctypes.sizeof(INPUT))
            
            # Small pause between loops to prevent CPU spike
            time.sleep(0.1)
            
        print("⏹️ ABORTED" if not self.playing else "✅ DONE!")
        self.playing = False
    
    def _save(self):
        if not self.events: return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"macro_{ts}.json")
        with open(path, 'w') as f: json.dump({"events": [e.to_dict() for e in self.events]}, f, indent=2)
        print(f"\n💾 Saved: macro_{ts}.json")
        
    def _load(self):
        patt = os.path.join(os.path.dirname(os.path.abspath(__file__)), "macro_*.json")
        files = glob.glob(patt)
        if not files: return
        latest = max(files, key=os.path.getctime)
        with open(latest, 'r') as f: self.events = [Event.from_dict(d) for d in json.load(f)['events']]
        print(f"\n📂 Loaded: {os.path.basename(latest)} ({len(self.events)} events)")
    
    def run(self):
        h = kernel32.GetModuleHandleW(None)
        self.kb_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._kb_proc, h, 0)
        self.mouse_hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._mouse_proc, h, 0)
        try:
            msg = wintypes.MSG()
            while self.running:
                if user32.GetMessageW(byref(msg), None, 0, 0) <= 0: break
                user32.TranslateMessage(byref(msg))
                user32.DispatchMessageW(byref(msg))
        finally:
            if self.kb_hook: user32.UnhookWindowsHookEx(self.kb_hook)
            if self.mouse_hook: user32.UnhookWindowsHookEx(self.mouse_hook)

if __name__ == "__main__":
    if not ctypes.windll.shell32.IsUserAnAdmin(): print("⚠️ Run as Administrator!")
    MacroRecorder().run()
