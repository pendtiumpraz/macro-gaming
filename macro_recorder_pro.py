"""
Macro Recorder Pro - Full GUI with Target App Selection
========================================================
Modern GUI macro recorder with:
- Keyboard + Mouse recording
- Target application selection for playback
- Works while using other apps

Controls:
- NUMPAD 1: Start/Stop Recording (global hotkey)
- NUMPAD 2: Playback (global hotkey)
- NUMPAD 3: Save (global hotkey)
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ctypes
from ctypes import wintypes, CFUNCTYPE, POINTER, c_int, byref, c_short, Structure
import time
import json
import os
import threading
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
import subprocess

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
VK_ESCAPE = 0x1B

VK_ALT = 0x12
VK_TAB = 0x09
VK_LALT = 0xA4
VK_RALT = 0xA5
VK_LWIN = 0x5B
VK_RWIN = 0x5C

EXCLUDED_KEYS = {VK_NUMPAD1, VK_NUMPAD2, VK_NUMPAD3, VK_ESCAPE, VK_ALT, VK_TAB, VK_LALT, VK_RALT, VK_LWIN, VK_RWIN}

VK_CODE_NAMES = {
    0x08: 'Backspace', 0x09: 'Tab', 0x0D: 'Enter', 0x10: 'Shift',
    0x11: 'Ctrl', 0x12: 'Alt', 0x20: 'Space', 0x25: '←', 0x26: '↑',
    0x27: '→', 0x28: '↓', 0x2E: 'Delete',
    0x30: '0', 0x31: '1', 0x32: '2', 0x33: '3', 0x34: '4',
    0x35: '5', 0x36: '6', 0x37: '7', 0x38: '8', 0x39: '9',
    0x41: 'A', 0x42: 'B', 0x43: 'C', 0x44: 'D', 0x45: 'E', 0x46: 'F',
    0x47: 'G', 0x48: 'H', 0x49: 'I', 0x4A: 'J', 0x4B: 'K', 0x4C: 'L',
    0x4D: 'M', 0x4E: 'N', 0x4F: 'O', 0x50: 'P', 0x51: 'Q', 0x52: 'R',
    0x53: 'S', 0x54: 'T', 0x55: 'U', 0x56: 'V', 0x57: 'W', 0x58: 'X',
    0x59: 'Y', 0x5A: 'Z',
    0x60: 'Num0', 0x61: 'Num1', 0x62: 'Num2', 0x63: 'Num3',
    0x64: 'Num4', 0x65: 'Num5', 0x66: 'Num6', 0x67: 'Num7',
    0x68: 'Num8', 0x69: 'Num9',
    0x70: 'F1', 0x71: 'F2', 0x72: 'F3', 0x73: 'F4', 0x74: 'F5', 0x75: 'F6',
    0x76: 'F7', 0x77: 'F8', 0x78: 'F9', 0x79: 'F10', 0x7A: 'F11', 0x7B: 'F12',
    0xA0: 'LShift', 0xA1: 'RShift', 0xA2: 'LCtrl', 0xA3: 'RCtrl',
}

# Structures
class KBDLLHOOKSTRUCT(Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]

class MSLLHOOKSTRUCT(Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]

HOOKPROC = CFUNCTYPE(c_int, c_int, wintypes.WPARAM, wintypes.LPARAM)

# Setup Windows API
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

user32.SetWindowsHookExW.argtypes = [c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK

user32.CallNextHookEx.argtypes = [wintypes.HHOOK, c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = c_int


@dataclass
class InputEvent:
    input_type: str
    event_type: str
    key_name: str
    vk_code: int
    scan_code: int
    timestamp: float
    delay_ms: float
    
    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data):
        return cls(**data)


class MacroRecorderProGUI:
    """Modern GUI Macro Recorder with target app selection."""
    
    COLORS = {
        'bg': '#0d1117',
        'card': '#161b22',
        'hover': '#21262d',
        'accent': '#58a6ff',
        'green': '#3fb950',
        'red': '#f85149',
        'orange': '#d29922',
        'purple': '#a371f7',
        'text': '#c9d1d9',
        'dim': '#8b949e',
    }
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("🎮 Macro Recorder Pro")
        self.root.geometry("950x800")
        self.root.configure(bg=self.COLORS['bg'])
        
        # State
        self.events: List[InputEvent] = []
        self.is_recording = False
        self.is_playing = False
        self.last_event_time = 0.0
        self.key_press_times: Dict[int, float] = {}
        self.mouse_press_times: Dict[str, float] = {}
        
        self.kb_hook = None
        self.mouse_hook = None
        self.target_hwnd = None
        self.target_app_name = "All Windows (Global)"
        
        self.playback_thread = None
        self.stop_playback = False
        
        # Callbacks
        self._kb_callback = HOOKPROC(self._keyboard_callback)
        self._mouse_callback = HOOKPROC(self._mouse_callback_fn)
        
        # Build UI
        self._build_ui()
        
        # Install hooks
        self._install_hooks()
        
        # Message pump
        self._pump_messages()
        
        # Refresh app list
        self._refresh_apps()
    
    def _build_ui(self):
        """Build the UI."""
        main = tk.Frame(self.root, bg=self.COLORS['bg'])
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)
        
        # Header
        header = tk.Frame(main, bg=self.COLORS['bg'])
        header.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(header, text="🎮 MACRO RECORDER PRO",
                font=('Segoe UI', 22, 'bold'),
                fg=self.COLORS['accent'],
                bg=self.COLORS['bg']).pack(side=tk.LEFT)
        
        # Admin status
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        status = "✅ Admin" if is_admin else "⚠️ Not Admin"
        color = self.COLORS['green'] if is_admin else self.COLORS['orange']
        tk.Label(header, text=status, font=('Segoe UI', 10),
                fg=color, bg=self.COLORS['bg']).pack(side=tk.RIGHT)
        
        # Target App Selection
        target_frame = tk.Frame(main, bg=self.COLORS['card'], padx=15, pady=12)
        target_frame.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(target_frame, text="🎯 Target Application for Playback:",
                font=('Segoe UI', 11, 'bold'),
                fg=self.COLORS['text'],
                bg=self.COLORS['card']).pack(side=tk.LEFT)
        
        self.app_var = tk.StringVar(value="All Windows (Global)")
        self.app_combo = ttk.Combobox(target_frame, 
                                      textvariable=self.app_var,
                                      width=50,
                                      state='readonly',
                                      font=('Segoe UI', 10))
        self.app_combo.pack(side=tk.LEFT, padx=15)
        self.app_combo.bind('<<ComboboxSelected>>', self._on_app_selected)
        
        refresh_btn = tk.Button(target_frame, text="🔄 Refresh",
                               font=('Segoe UI', 10),
                               bg=self.COLORS['hover'],
                               fg=self.COLORS['text'],
                               relief=tk.FLAT,
                               command=self._refresh_apps)
        refresh_btn.pack(side=tk.LEFT)
        
        # Control buttons
        controls = tk.Frame(main, bg=self.COLORS['bg'])
        controls.pack(fill=tk.X, pady=(0, 15))
        
        self.record_btn = tk.Button(controls, text="🔴  RECORD",
                                   font=('Segoe UI', 12, 'bold'),
                                   bg=self.COLORS['red'],
                                   fg='white', width=14, height=2,
                                   relief=tk.FLAT,
                                   command=self._toggle_recording)
        self.record_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        tk.Label(controls, text="Num1", font=('Segoe UI', 8),
                fg=self.COLORS['dim'], bg=self.COLORS['bg']).pack(side=tk.LEFT, padx=(0, 15))
        
        self.play_btn = tk.Button(controls, text="▶️  PLAY",
                                 font=('Segoe UI', 12, 'bold'),
                                 bg=self.COLORS['green'],
                                 fg='white', width=14, height=2,
                                 relief=tk.FLAT,
                                 command=self._toggle_playback)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        tk.Label(controls, text="Num2", font=('Segoe UI', 8),
                fg=self.COLORS['dim'], bg=self.COLORS['bg']).pack(side=tk.LEFT, padx=(0, 15))
        
        self.save_btn = tk.Button(controls, text="💾  SAVE",
                                 font=('Segoe UI', 11),
                                 bg=self.COLORS['accent'],
                                 fg='white', width=10, height=2,
                                 relief=tk.FLAT,
                                 command=self._save_macro)
        self.save_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.load_btn = tk.Button(controls, text="📂  LOAD",
                                 font=('Segoe UI', 11),
                                 bg=self.COLORS['purple'],
                                 fg='white', width=10, height=2,
                                 relief=tk.FLAT,
                                 command=self._load_macro)
        self.load_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.clear_btn = tk.Button(controls, text="🗑️  CLEAR",
                                  font=('Segoe UI', 11),
                                  bg=self.COLORS['hover'],
                                  fg=self.COLORS['text'], width=10, height=2,
                                  relief=tk.FLAT,
                                  command=self._clear_events)
        self.clear_btn.pack(side=tk.LEFT)
        
        # Options
        options = tk.Frame(main, bg=self.COLORS['card'], padx=15, pady=10)
        options.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(options, text="Repeat:", font=('Segoe UI', 10),
                fg=self.COLORS['text'], bg=self.COLORS['card']).pack(side=tk.LEFT)
        
        self.repeat_var = tk.StringVar(value="1")
        tk.Spinbox(options, from_=1, to=999, width=5,
                  textvariable=self.repeat_var,
                  font=('Segoe UI', 10)).pack(side=tk.LEFT, padx=5)
        
        tk.Label(options, text="times", font=('Segoe UI', 10),
                fg=self.COLORS['dim'], bg=self.COLORS['card']).pack(side=tk.LEFT, padx=(0, 30))
        
        tk.Label(options, text="Start Delay:", font=('Segoe UI', 10),
                fg=self.COLORS['text'], bg=self.COLORS['card']).pack(side=tk.LEFT)
        
        self.delay_var = tk.StringVar(value="1000")
        tk.Spinbox(options, from_=0, to=10000, increment=100, width=6,
                  textvariable=self.delay_var,
                  font=('Segoe UI', 10)).pack(side=tk.LEFT, padx=5)
        
        tk.Label(options, text="ms", font=('Segoe UI', 10),
                fg=self.COLORS['dim'], bg=self.COLORS['card']).pack(side=tk.LEFT)
        
        self.status_label = tk.Label(options, text="● READY",
                                    font=('Segoe UI', 11, 'bold'),
                                    fg=self.COLORS['green'],
                                    bg=self.COLORS['card'])
        self.status_label.pack(side=tk.RIGHT)
        
        # Stats
        stats = tk.Frame(main, bg=self.COLORS['card'], padx=15, pady=10)
        stats.pack(fill=tk.X, pady=(0, 15))
        
        self.events_label = tk.Label(stats, text="Events: 0",
                                    font=('Segoe UI', 11, 'bold'),
                                    fg=self.COLORS['accent'],
                                    bg=self.COLORS['card'])
        self.events_label.pack(side=tk.LEFT, padx=(0, 30))
        
        self.duration_label = tk.Label(stats, text="Duration: 0.00s",
                                      font=('Segoe UI', 11, 'bold'),
                                      fg=self.COLORS['green'],
                                      bg=self.COLORS['card'])
        self.duration_label.pack(side=tk.LEFT, padx=(0, 30))
        
        self.target_label = tk.Label(stats, text="Target: All Windows",
                                    font=('Segoe UI', 10),
                                    fg=self.COLORS['orange'],
                                    bg=self.COLORS['card'])
        self.target_label.pack(side=tk.RIGHT)
        
        # Event list
        list_frame = tk.Frame(main, bg=self.COLORS['card'])
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Canvas for scrolling
        canvas = tk.Canvas(list_frame, bg=self.COLORS['card'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=canvas.yview)
        
        self.events_frame = tk.Frame(canvas, bg=self.COLORS['card'])
        
        canvas.create_window((0, 0), window=self.events_frame, anchor=tk.NW)
        canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas = canvas
        self.events_frame.bind('<Configure>',
                              lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind_all('<MouseWheel>',
                       lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), 'units'))
        
        # Footer
        footer = tk.Frame(main, bg=self.COLORS['bg'])
        footer.pack(fill=tk.X)
        
        tk.Label(footer, 
                text="💡 Hotkeys: Num1=Record | Num2=Play | Num3=Save | Works globally!",
                font=('Segoe UI', 9),
                fg=self.COLORS['dim'],
                bg=self.COLORS['bg']).pack(side=tk.LEFT)
    
    def _refresh_apps(self):
        """Refresh list of running applications."""
        apps = ["All Windows (Global)"]
        self.windows = {"All Windows (Global)": None}
        
        def enum_callback(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buffer, length + 1)
                    title = buffer.value
                    if title and len(title) > 2:
                        apps.append(title[:60])
                        self.windows[title[:60]] = hwnd
            return True
        
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows(WNDENUMPROC(enum_callback), 0)
        
        self.app_combo['values'] = apps
        self.app_combo.set("All Windows (Global)")
    
    def _on_app_selected(self, event):
        """Handle app selection."""
        selected = self.app_var.get()
        self.target_hwnd = self.windows.get(selected)
        self.target_app_name = selected
        
        if self.target_hwnd:
            self.target_label.config(text=f"Target: {selected[:30]}...")
        else:
            self.target_label.config(text="Target: All Windows")
    
    def _install_hooks(self):
        """Install keyboard and mouse hooks."""
        h_module = kernel32.GetModuleHandleW(None)
        
        self.kb_hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._kb_callback, h_module, 0)
        self.mouse_hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._mouse_callback, h_module, 0)
        
        if self.kb_hook and self.mouse_hook:
            self.status_label.config(text="● HOOKS ACTIVE", fg=self.COLORS['green'])
    
    def _uninstall_hooks(self):
        """Uninstall hooks."""
        if self.kb_hook:
            user32.UnhookWindowsHookEx(self.kb_hook)
        if self.mouse_hook:
            user32.UnhookWindowsHookEx(self.mouse_hook)
    
    def _pump_messages(self):
        """Pump Windows messages."""
        try:
            msg = wintypes.MSG()
            while user32.PeekMessageW(byref(msg), None, 0, 0, 1):
                user32.TranslateMessage(byref(msg))
                user32.DispatchMessageW(byref(msg))
        except:
            pass
        self.root.after(10, self._pump_messages)
    
    def _keyboard_callback(self, nCode, wParam, lParam):
        """Keyboard hook callback."""
        if nCode >= 0:
            kb = ctypes.cast(lParam, POINTER(KBDLLHOOKSTRUCT)).contents
            vk = kb.vkCode
            scan = kb.scanCode
            
            is_down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
            is_up = wParam in (WM_KEYUP, WM_SYSKEYUP)
            
            # Hotkeys
            if is_down:
                if vk == VK_NUMPAD1:
                    self.root.after(0, self._toggle_recording)
                elif vk == VK_NUMPAD2:
                    self.root.after(0, self._toggle_playback)
                elif vk == VK_NUMPAD3:
                    self.root.after(0, self._save_macro)
            
            # Record
            if self.is_recording and vk not in EXCLUDED_KEYS:
                self.root.after(0, lambda: self._record_key(vk, scan, is_down, is_up))
        
        return user32.CallNextHookEx(self.kb_hook, nCode, wParam, lParam)
    
    def _mouse_callback_fn(self, nCode, wParam, lParam):
        """Mouse hook callback."""
        if nCode >= 0 and self.is_recording:
            mouse = ctypes.cast(lParam, POINTER(MSLLHOOKSTRUCT)).contents
            
            if wParam == WM_LBUTTONDOWN:
                self.root.after(0, lambda: self._record_mouse("left", "down", 0))
            elif wParam == WM_LBUTTONUP:
                self.root.after(0, lambda: self._record_mouse("left", "up", 0))
            elif wParam == WM_RBUTTONDOWN:
                self.root.after(0, lambda: self._record_mouse("right", "down", 0))
            elif wParam == WM_RBUTTONUP:
                self.root.after(0, lambda: self._record_mouse("right", "up", 0))
            elif wParam == WM_MBUTTONDOWN:
                self.root.after(0, lambda: self._record_mouse("middle", "down", 0))
            elif wParam == WM_MBUTTONUP:
                self.root.after(0, lambda: self._record_mouse("middle", "up", 0))
            elif wParam == WM_MOUSEWHEEL:
                delta = c_short(mouse.mouseData >> 16).value
                direction = "scroll_up" if delta > 0 else "scroll_down"
                amount = abs(delta) // 120
                self.root.after(0, lambda: self._record_mouse(direction, "scroll", amount))
        
        return user32.CallNextHookEx(self.mouse_hook, nCode, wParam, lParam)
    
    def _record_key(self, vk, scan, is_down, is_up):
        """Record keyboard event."""
        current = time.perf_counter()
        delay = 0 if self.last_event_time == 0 else (current - self.last_event_time) * 1000
        
        key_name = VK_CODE_NAMES.get(vk, f"Key_{vk}")
        event_type = "key_down" if is_down else "key_up" if is_up else None
        if not event_type:
            return
        
        event = InputEvent("keyboard", event_type, key_name, vk, scan, current, round(delay, 2))
        self.events.append(event)
        self.last_event_time = current
        
        self._add_event_row(event)
        self._update_stats()
    
    def _record_mouse(self, button, action, amount):
        """Record mouse event."""
        current = time.perf_counter()
        delay = 0 if self.last_event_time == 0 else (current - self.last_event_time) * 1000
        
        event_type = f"mouse_{action}" if action != "scroll" else "scroll"
        
        event = InputEvent("mouse", event_type, button, 0, amount, current, round(delay, 2))
        self.events.append(event)
        self.last_event_time = current
        
        self._add_event_row(event)
        self._update_stats()
    
    def _add_event_row(self, event: InputEvent):
        """Add event row to list."""
        row = tk.Frame(self.events_frame, bg=self.COLORS['card'], pady=2)
        row.pack(fill=tk.X, padx=5)
        
        # Icon
        if event.input_type == "keyboard":
            icon = "⬇️ ⌨️" if "down" in event.event_type else "⬆️ ⌨️"
            color = self.COLORS['green'] if "down" in event.event_type else self.COLORS['red']
        elif "scroll" in event.event_type:
            icon = "🔃 🖱️"
            color = self.COLORS['purple']
        else:
            icon = "⬇️ 🖱️" if "down" in event.event_type else "⬆️ 🖱️"
            color = self.COLORS['green'] if "down" in event.event_type else self.COLORS['red']
        
        tk.Label(row, text=icon, font=('Segoe UI', 10), fg=color,
                bg=self.COLORS['card'], width=6).pack(side=tk.LEFT)
        
        tk.Label(row, text=event.key_name, font=('Segoe UI', 10, 'bold'),
                fg=self.COLORS['accent'], bg=self.COLORS['card'], width=12).pack(side=tk.LEFT)
        
        tk.Label(row, text=f"{event.delay_ms:.1f}ms", font=('Segoe UI', 10),
                fg=self.COLORS['text'], bg=self.COLORS['card'], width=10).pack(side=tk.LEFT)
        
        # Auto scroll
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)
    
    def _update_stats(self):
        """Update statistics."""
        self.events_label.config(text=f"Events: {len(self.events)}")
        if self.events:
            total = sum(e.delay_ms for e in self.events)
            self.duration_label.config(text=f"Duration: {total/1000:.2f}s")
    
    def _toggle_recording(self):
        """Toggle recording."""
        if self.is_playing:
            return
        
        if self.is_recording:
            self.is_recording = False
            self.record_btn.config(text="🔴  RECORD", bg=self.COLORS['red'])
            self.status_label.config(text="● STOPPED", fg=self.COLORS['text'])
        else:
            self.events = []
            self.last_event_time = 0
            for w in self.events_frame.winfo_children():
                w.destroy()
            
            self.is_recording = True
            self.record_btn.config(text="⏹️  STOP", bg=self.COLORS['orange'])
            self.status_label.config(text="● RECORDING", fg=self.COLORS['red'])
            self._update_stats()
    
    def _toggle_playback(self):
        """Toggle playback."""
        if self.is_recording:
            return
        
        if self.is_playing:
            self.stop_playback = True
            self.is_playing = False
            self.play_btn.config(text="▶️  PLAY", bg=self.COLORS['green'])
            self.status_label.config(text="● STOPPED", fg=self.COLORS['text'])
        else:
            if not self.events:
                messagebox.showwarning("No Events", "Record something first!")
                return
            
            self.is_playing = True
            self.stop_playback = False
            self.play_btn.config(text="⏹️  STOP", bg=self.COLORS['orange'])
            self.status_label.config(text="● PLAYING", fg=self.COLORS['accent'])
            
            self.playback_thread = threading.Thread(target=self._playback_worker, daemon=True)
            self.playback_thread.start()
    
    def _playback_worker(self):
        """Playback events."""
        try:
            delay = int(self.delay_var.get())
            time.sleep(delay / 1000)
        except:
            time.sleep(1)
        
        try:
            repeats = int(self.repeat_var.get())
        except:
            repeats = 1
        
        # Focus target window if selected
        if self.target_hwnd:
            user32.SetForegroundWindow(self.target_hwnd)
            time.sleep(0.1)
        
        for _ in range(repeats):
            if self.stop_playback:
                break
            
            for event in self.events:
                if self.stop_playback:
                    break
                
                # Re-focus target if needed
                if self.target_hwnd:
                    current_fg = user32.GetForegroundWindow()
                    if current_fg != self.target_hwnd:
                        user32.SetForegroundWindow(self.target_hwnd)
                        time.sleep(0.05)
                
                if event.delay_ms > 0:
                    time.sleep(event.delay_ms / 1000)
                
                if event.input_type == "keyboard":
                    self._send_key(event.vk_code, event.scan_code, "up" in event.event_type)
                elif event.input_type == "mouse":
                    if "scroll" in event.event_type:
                        self._send_scroll(event.key_name, event.scan_code)
                    else:
                        self._send_mouse(event.key_name, "up" in event.event_type)
        
        self.root.after(0, self._playback_finished)
    
    def _send_key(self, vk, scan, up):
        """Send keyboard input."""
        flags = 0x0008  # SCANCODE
        if up:
            flags |= 0x0002  # KEYUP
        
        class KEYBDINPUT(Structure):
            _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                       ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                       ("dwExtraInfo", ctypes.c_void_p)]
        
        class INPUT(Structure):
            _fields_ = [("type", wintypes.DWORD), ("ki", KEYBDINPUT),
                       ("padding", ctypes.c_ubyte * 8)]
        
        ki = KEYBDINPUT(wVk=0, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0)
        inp = INPUT(type=1, ki=ki)
        user32.SendInput(1, byref(inp), ctypes.sizeof(INPUT))
    
    def _send_mouse(self, button, up):
        """Send mouse click."""
        flags = {
            ("left", False): 0x0002, ("left", True): 0x0004,
            ("right", False): 0x0008, ("right", True): 0x0010,
            ("middle", False): 0x0020, ("middle", True): 0x0040,
        }.get((button, up), 0)
        
        class MOUSEINPUT(Structure):
            _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                       ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                       ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_void_p)]
        
        class INPUT(Structure):
            _fields_ = [("type", wintypes.DWORD), ("mi", MOUSEINPUT),
                       ("padding", ctypes.c_ubyte * 8)]
        
        mi = MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=flags, time=0, dwExtraInfo=0)
        inp = INPUT(type=0, mi=mi)
        user32.SendInput(1, byref(inp), ctypes.sizeof(INPUT))
    
    def _send_scroll(self, direction, amount):
        """Send scroll."""
        delta = amount * 120
        if "down" in direction:
            delta = -delta
        
        class MOUSEINPUT(Structure):
            _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                       ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                       ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_void_p)]
        
        class INPUT(Structure):
            _fields_ = [("type", wintypes.DWORD), ("mi", MOUSEINPUT),
                       ("padding", ctypes.c_ubyte * 8)]
        
        mi = MOUSEINPUT(dx=0, dy=0, mouseData=delta, dwFlags=0x0800, time=0, dwExtraInfo=0)
        inp = INPUT(type=0, mi=mi)
        user32.SendInput(1, byref(inp), ctypes.sizeof(INPUT))
    
    def _playback_finished(self):
        """Playback finished."""
        self.is_playing = False
        self.play_btn.config(text="▶️  PLAY", bg=self.COLORS['green'])
        self.status_label.config(text="● READY", fg=self.COLORS['green'])
    
    def _save_macro(self):
        """Save macro."""
        if not self.events:
            messagebox.showwarning("No Events", "Nothing to save!")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
            initialfile=f"macro_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        if filename:
            data = {
                "version": "3.0",
                "events": [e.to_dict() for e in self.events]
            }
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            messagebox.showinfo("Saved", f"Saved {len(self.events)} events!")
    
    def _load_macro(self):
        """Load macro."""
        filename = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        
        if filename:
            try:
                with open(filename) as f:
                    data = json.load(f)
                
                self.events = [InputEvent.from_dict(e) for e in data["events"]]
                
                for w in self.events_frame.winfo_children():
                    w.destroy()
                for e in self.events:
                    self._add_event_row(e)
                
                self._update_stats()
                messagebox.showinfo("Loaded", f"Loaded {len(self.events)} events!")
            except Exception as e:
                messagebox.showerror("Error", str(e))
    
    def _clear_events(self):
        """Clear events."""
        self.events = []
        for w in self.events_frame.winfo_children():
            w.destroy()
        self._update_stats()
    
    def on_closing(self):
        """Handle close."""
        self._uninstall_hooks()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = MacroRecorderProGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
