"""
Macro Recorder GUI - Low Level Version with Modern UI
======================================================
Beautiful GUI with Windows low-level keyboard hooks for game compatibility.
Features glassmorphism-inspired dark theme with smooth animations.

Controls:
- F9: Start/Stop Recording (works in-game!)
- F10: Playback macro (works in-game!)
- F11: Save macro
- ESC: Exit

MUST RUN AS ADMINISTRATOR for game compatibility!
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ctypes
from ctypes import wintypes, CFUNCTYPE, POINTER, c_int, byref
import time
import json
import os
import threading
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional

# Windows API constants
WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

# Virtual key codes
VK_F9 = 0x78
VK_F10 = 0x79
VK_F11 = 0x7A
VK_F12 = 0x7B
VK_ESCAPE = 0x1B

# Keys to exclude (alt-tab, windows key)
VK_ALT = 0x12
VK_TAB = 0x09
VK_LALT = 0xA4
VK_RALT = 0xA5
VK_LWIN = 0x5B
VK_RWIN = 0x5C

EXCLUDED_KEYS = {VK_F9, VK_F10, VK_F11, VK_F12, VK_ESCAPE, VK_ALT, VK_TAB, VK_LALT, VK_RALT, VK_LWIN, VK_RWIN}

# Key name mapping
VK_CODE_NAMES = {
    0x08: 'Backspace', 0x09: 'Tab', 0x0D: 'Enter', 0x10: 'Shift',
    0x11: 'Ctrl', 0x12: 'Alt', 0x13: 'Pause', 0x14: 'CapsLock',
    0x1B: 'Esc', 0x20: 'Space', 0x21: 'PgUp', 0x22: 'PgDown',
    0x23: 'End', 0x24: 'Home', 0x25: '←', 0x26: '↑',
    0x27: '→', 0x28: '↓', 0x2C: 'PrtSc', 0x2D: 'Insert',
    0x2E: 'Delete', 0x30: '0', 0x31: '1', 0x32: '2', 0x33: '3',
    0x34: '4', 0x35: '5', 0x36: '6', 0x37: '7', 0x38: '8', 0x39: '9',
    0x41: 'A', 0x42: 'B', 0x43: 'C', 0x44: 'D', 0x45: 'E', 0x46: 'F',
    0x47: 'G', 0x48: 'H', 0x49: 'I', 0x4A: 'J', 0x4B: 'K', 0x4C: 'L',
    0x4D: 'M', 0x4E: 'N', 0x4F: 'O', 0x50: 'P', 0x51: 'Q', 0x52: 'R',
    0x53: 'S', 0x54: 'T', 0x55: 'U', 0x56: 'V', 0x57: 'W', 0x58: 'X',
    0x59: 'Y', 0x5A: 'Z', 0x5B: 'LWin', 0x5C: 'RWin',
    0x60: 'Num0', 0x61: 'Num1', 0x62: 'Num2', 0x63: 'Num3',
    0x64: 'Num4', 0x65: 'Num5', 0x66: 'Num6', 0x67: 'Num7',
    0x68: 'Num8', 0x69: 'Num9', 0x6A: 'Num*', 0x6B: 'Num+',
    0x6D: 'Num-', 0x6E: 'Num.', 0x6F: 'Num/',
    0x70: 'F1', 0x71: 'F2', 0x72: 'F3', 0x73: 'F4', 0x74: 'F5', 0x75: 'F6',
    0x76: 'F7', 0x77: 'F8', 0x78: 'F9', 0x79: 'F10', 0x7A: 'F11', 0x7B: 'F12',
    0x90: 'NumLock', 0x91: 'ScrollLock',
    0xA0: 'LShift', 0xA1: 'RShift', 0xA2: 'LCtrl', 0xA3: 'RCtrl',
    0xA4: 'LAlt', 0xA5: 'RAlt',
    0xBA: ';', 0xBB: '=', 0xBC: ',', 0xBD: '-', 0xBE: '.', 0xBF: '/',
    0xC0: '`', 0xDB: '[', 0xDC: '\\', 0xDD: ']', 0xDE: "'",
}

# Windows structures
class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]

HOOKPROC = CFUNCTYPE(c_int, c_int, wintypes.WPARAM, POINTER(KBDLLHOOKSTRUCT))

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

SetWindowsHookExW = user32.SetWindowsHookExW
SetWindowsHookExW.argtypes = [c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
SetWindowsHookExW.restype = wintypes.HHOOK

UnhookWindowsHookEx = user32.UnhookWindowsHookEx
CallNextHookEx = user32.CallNextHookEx
GetModuleHandleW = kernel32.GetModuleHandleW
GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
GetModuleHandleW.restype = wintypes.HMODULE


@dataclass
class KeyEvent:
    event_type: str
    key_name: str
    vk_code: int
    scan_code: int
    timestamp: float
    delay_ms: float
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'KeyEvent':
        return cls(**data)


class ModernMacroRecorderGUI:
    """Modern GUI Macro Recorder with Low-Level Hooks"""
    
    # Color scheme - Dark modern theme
    COLORS = {
        'bg_dark': '#0d1117',
        'bg_card': '#161b22',
        'bg_hover': '#21262d',
        'accent': '#58a6ff',
        'accent_green': '#3fb950',
        'accent_red': '#f85149',
        'accent_orange': '#d29922',
        'accent_purple': '#a371f7',
        'text': '#c9d1d9',
        'text_dim': '#8b949e',
        'border': '#30363d',
    }
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("🎮 Macro Recorder Pro")
        self.root.geometry("1000x750")
        self.root.configure(bg=self.COLORS['bg_dark'])
        self.root.resizable(True, True)
        
        # State
        self.events: List[KeyEvent] = []
        self.is_recording = False
        self.is_playing = False
        self.last_event_time = 0.0
        self.key_press_times: Dict[int, float] = {}
        self.key_hold_times: Dict[str, float] = {}
        
        self.hook_handle = None
        self.playback_thread: Optional[threading.Thread] = None
        self.stop_playback_flag = False
        
        # Keep callback reference
        self._hook_callback = HOOKPROC(self._keyboard_hook_callback)
        
        # Build UI
        self._build_ui()
        
        # Install hook
        self._install_hook()
        
        # Start message pump
        self._pump_messages()
    
    def _build_ui(self):
        """Build the modern UI."""
        # Main container with padding
        main = tk.Frame(self.root, bg=self.COLORS['bg_dark'])
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Header
        self._build_header(main)
        
        # Control buttons
        self._build_controls(main)
        
        # Options bar
        self._build_options(main)
        
        # Stats panel
        self._build_stats(main)
        
        # Event list
        self._build_event_list(main)
        
        # Footer
        self._build_footer(main)
    
    def _build_header(self, parent):
        """Build header section."""
        header = tk.Frame(parent, bg=self.COLORS['bg_dark'])
        header.pack(fill=tk.X, pady=(0, 20))
        
        # Title
        title = tk.Label(header, 
                        text="🎮 MACRO RECORDER PRO",
                        font=('Segoe UI', 24, 'bold'),
                        fg=self.COLORS['accent'],
                        bg=self.COLORS['bg_dark'])
        title.pack(side=tk.LEFT)
        
        # Admin status
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        status_text = "✅ Administrator" if is_admin else "⚠️ Not Admin"
        status_color = self.COLORS['accent_green'] if is_admin else self.COLORS['accent_orange']
        
        status = tk.Label(header,
                         text=status_text,
                         font=('Segoe UI', 10),
                         fg=status_color,
                         bg=self.COLORS['bg_dark'])
        status.pack(side=tk.RIGHT, padx=10)
        
        # Subtitle
        subtitle = tk.Label(header,
                           text="Low-Level Keyboard Hook • Works In-Game",
                           font=('Segoe UI', 10),
                           fg=self.COLORS['text_dim'],
                           bg=self.COLORS['bg_dark'])
        subtitle.pack(side=tk.RIGHT)
    
    def _build_controls(self, parent):
        """Build control buttons."""
        controls = tk.Frame(parent, bg=self.COLORS['bg_dark'])
        controls.pack(fill=tk.X, pady=(0, 15))
        
        # Record button
        self.record_btn = tk.Button(controls,
                                   text="🔴  RECORD",
                                   font=('Segoe UI', 13, 'bold'),
                                   bg=self.COLORS['accent_red'],
                                   fg='white',
                                   activebackground='#da3633',
                                   activeforeground='white',
                                   width=14,
                                   height=2,
                                   relief=tk.FLAT,
                                   cursor='hand2',
                                   command=self._toggle_recording)
        self.record_btn.pack(side=tk.LEFT, padx=(0, 10))
        self._add_hover_effect(self.record_btn, self.COLORS['accent_red'], '#da3633')
        
        # F9 label
        f9_label = tk.Label(controls, text="F9", font=('Segoe UI', 9),
                           fg=self.COLORS['text_dim'], bg=self.COLORS['bg_dark'])
        f9_label.pack(side=tk.LEFT, padx=(0, 15))
        
        # Play button
        self.play_btn = tk.Button(controls,
                                 text="▶️  PLAY",
                                 font=('Segoe UI', 13, 'bold'),
                                 bg=self.COLORS['accent_green'],
                                 fg='white',
                                 activebackground='#2ea043',
                                 activeforeground='white',
                                 width=14,
                                 height=2,
                                 relief=tk.FLAT,
                                 cursor='hand2',
                                 command=self._toggle_playback)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 10))
        self._add_hover_effect(self.play_btn, self.COLORS['accent_green'], '#2ea043')
        
        # F10 label
        f10_label = tk.Label(controls, text="F10", font=('Segoe UI', 9),
                            fg=self.COLORS['text_dim'], bg=self.COLORS['bg_dark'])
        f10_label.pack(side=tk.LEFT, padx=(0, 15))
        
        # Save button
        self.save_btn = tk.Button(controls,
                                 text="💾  SAVE",
                                 font=('Segoe UI', 11),
                                 bg=self.COLORS['accent'],
                                 fg='white',
                                 activebackground='#388bfd',
                                 width=10,
                                 height=2,
                                 relief=tk.FLAT,
                                 cursor='hand2',
                                 command=self._save_macro)
        self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        self._add_hover_effect(self.save_btn, self.COLORS['accent'], '#388bfd')
        
        # Load button
        self.load_btn = tk.Button(controls,
                                 text="📂  LOAD",
                                 font=('Segoe UI', 11),
                                 bg=self.COLORS['accent_purple'],
                                 fg='white',
                                 activebackground='#8957e5',
                                 width=10,
                                 height=2,
                                 relief=tk.FLAT,
                                 cursor='hand2',
                                 command=self._load_macro)
        self.load_btn.pack(side=tk.LEFT, padx=(0, 10))
        self._add_hover_effect(self.load_btn, self.COLORS['accent_purple'], '#8957e5')
        
        # Clear button
        self.clear_btn = tk.Button(controls,
                                  text="🗑️  CLEAR",
                                  font=('Segoe UI', 11),
                                  bg=self.COLORS['bg_hover'],
                                  fg=self.COLORS['text'],
                                  activebackground=self.COLORS['border'],
                                  width=10,
                                  height=2,
                                  relief=tk.FLAT,
                                  cursor='hand2',
                                  command=self._clear_events)
        self.clear_btn.pack(side=tk.LEFT)
        self._add_hover_effect(self.clear_btn, self.COLORS['bg_hover'], self.COLORS['border'])
    
    def _build_options(self, parent):
        """Build options bar."""
        options = tk.Frame(parent, bg=self.COLORS['bg_card'], padx=15, pady=10)
        options.pack(fill=tk.X, pady=(0, 15))
        
        # Repeat count
        repeat_label = tk.Label(options, text="Repeat:", font=('Segoe UI', 10),
                               fg=self.COLORS['text'], bg=self.COLORS['bg_card'])
        repeat_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.repeat_var = tk.StringVar(value="1")
        repeat_spin = tk.Spinbox(options, from_=1, to=999, width=5,
                                textvariable=self.repeat_var,
                                font=('Segoe UI', 10),
                                bg=self.COLORS['bg_hover'],
                                fg=self.COLORS['text'],
                                buttonbackground=self.COLORS['bg_hover'],
                                relief=tk.FLAT)
        repeat_spin.pack(side=tk.LEFT, padx=(0, 5))
        
        times_label = tk.Label(options, text="times", font=('Segoe UI', 10),
                              fg=self.COLORS['text_dim'], bg=self.COLORS['bg_card'])
        times_label.pack(side=tk.LEFT, padx=(0, 30))
        
        # Start delay
        delay_label = tk.Label(options, text="Start Delay:", font=('Segoe UI', 10),
                              fg=self.COLORS['text'], bg=self.COLORS['bg_card'])
        delay_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.delay_var = tk.StringVar(value="1000")
        delay_spin = tk.Spinbox(options, from_=0, to=10000, increment=100,
                               width=6, textvariable=self.delay_var,
                               font=('Segoe UI', 10),
                               bg=self.COLORS['bg_hover'],
                               fg=self.COLORS['text'],
                               buttonbackground=self.COLORS['bg_hover'],
                               relief=tk.FLAT)
        delay_spin.pack(side=tk.LEFT, padx=(0, 5))
        
        ms_label = tk.Label(options, text="ms", font=('Segoe UI', 10),
                           fg=self.COLORS['text_dim'], bg=self.COLORS['bg_card'])
        ms_label.pack(side=tk.LEFT)
        
        # Status indicator
        self.status_indicator = tk.Label(options,
                                        text="● READY",
                                        font=('Segoe UI', 11, 'bold'),
                                        fg=self.COLORS['text'],
                                        bg=self.COLORS['bg_card'])
        self.status_indicator.pack(side=tk.RIGHT)
    
    def _build_stats(self, parent):
        """Build statistics panel."""
        stats = tk.Frame(parent, bg=self.COLORS['bg_card'], padx=15, pady=12)
        stats.pack(fill=tk.X, pady=(0, 15))
        
        # Events count
        self.events_label = tk.Label(stats,
                                    text="Events: 0",
                                    font=('Segoe UI', 12, 'bold'),
                                    fg=self.COLORS['accent'],
                                    bg=self.COLORS['bg_card'])
        self.events_label.pack(side=tk.LEFT, padx=(0, 30))
        
        # Duration
        self.duration_label = tk.Label(stats,
                                      text="Duration: 0.00s",
                                      font=('Segoe UI', 12, 'bold'),
                                      fg=self.COLORS['accent_green'],
                                      bg=self.COLORS['bg_card'])
        self.duration_label.pack(side=tk.LEFT, padx=(0, 30))
        
        # Key presses
        self.presses_label = tk.Label(stats,
                                     text="Presses: 0",
                                     font=('Segoe UI', 11),
                                     fg=self.COLORS['text'],
                                     bg=self.COLORS['bg_card'])
        self.presses_label.pack(side=tk.LEFT, padx=(0, 30))
        
        # Key releases
        self.releases_label = tk.Label(stats,
                                      text="Releases: 0",
                                      font=('Segoe UI', 11),
                                      fg=self.COLORS['text'],
                                      bg=self.COLORS['bg_card'])
        self.releases_label.pack(side=tk.LEFT)
    
    def _build_event_list(self, parent):
        """Build event list with treeview."""
        list_frame = tk.Frame(parent, bg=self.COLORS['bg_card'])
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        # Header
        header = tk.Frame(list_frame, bg=self.COLORS['bg_hover'], pady=8)
        header.pack(fill=tk.X)
        
        headers = [("", 40), ("Type", 100), ("Key", 120), ("Delay (ms)", 120),
                   ("Hold (ms)", 120), ("VK Code", 80), ("Scan Code", 80)]
        
        for text, width in headers:
            lbl = tk.Label(header, text=text, font=('Segoe UI', 10, 'bold'),
                          fg=self.COLORS['accent'], bg=self.COLORS['bg_hover'],
                          width=width//10)
            lbl.pack(side=tk.LEFT, padx=5)
        
        # Scrollable frame
        canvas_frame = tk.Frame(list_frame, bg=self.COLORS['bg_card'])
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas and scrollbar
        self.canvas = tk.Canvas(canvas_frame, bg=self.COLORS['bg_card'],
                               highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL,
                                 command=self.canvas.yview)
        
        self.events_frame = tk.Frame(self.canvas, bg=self.COLORS['bg_card'])
        
        self.canvas.create_window((0, 0), window=self.events_frame, anchor=tk.NW)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Update scroll region
        self.events_frame.bind('<Configure>', 
                              lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        
        # Mouse wheel scrolling
        self.canvas.bind_all('<MouseWheel>', 
                            lambda e: self.canvas.yview_scroll(int(-1*(e.delta/120)), 'units'))
    
    def _build_footer(self, parent):
        """Build footer."""
        footer = tk.Frame(parent, bg=self.COLORS['bg_dark'])
        footer.pack(fill=tk.X)
        
        info = tk.Label(footer,
                       text="💡 Hotkeys work in-game! | F9=Record | F10=Play | F11=Save | Alt+Tab excluded",
                       font=('Segoe UI', 9),
                       fg=self.COLORS['text_dim'],
                       bg=self.COLORS['bg_dark'])
        info.pack(side=tk.LEFT)
        
        version = tk.Label(footer,
                          text="v2.0 Low-Level",
                          font=('Segoe UI', 9),
                          fg=self.COLORS['text_dim'],
                          bg=self.COLORS['bg_dark'])
        version.pack(side=tk.RIGHT)
    
    def _add_hover_effect(self, button, normal_color, hover_color):
        """Add hover effect to button."""
        button.bind('<Enter>', lambda e: button.config(bg=hover_color))
        button.bind('<Leave>', lambda e: button.config(bg=normal_color))
    
    def _add_event_row(self, event: KeyEvent, hold_ms: float = 0):
        """Add event row to list."""
        row = tk.Frame(self.events_frame, bg=self.COLORS['bg_card'], pady=3)
        row.pack(fill=tk.X, padx=5)
        
        # Alternate row colors
        row_count = len(self.events_frame.winfo_children())
        if row_count % 2 == 0:
            row.configure(bg=self.COLORS['bg_hover'])
            bg = self.COLORS['bg_hover']
        else:
            bg = self.COLORS['bg_card']
        
        # Icon
        icon = "⬇️" if event.event_type == "key_down" else "⬆️"
        icon_color = self.COLORS['accent_green'] if event.event_type == "key_down" else self.COLORS['accent_red']
        
        tk.Label(row, text=icon, font=('Segoe UI', 12), fg=icon_color, bg=bg, width=4).pack(side=tk.LEFT)
        
        # Type
        type_text = "Press" if event.event_type == "key_down" else "Release"
        tk.Label(row, text=type_text, font=('Segoe UI', 10), fg=self.COLORS['text'], bg=bg, width=10).pack(side=tk.LEFT)
        
        # Key
        tk.Label(row, text=event.key_name, font=('Segoe UI', 10, 'bold'), 
                fg=self.COLORS['accent'], bg=bg, width=12).pack(side=tk.LEFT)
        
        # Delay
        tk.Label(row, text=f"{event.delay_ms:.2f}", font=('Segoe UI', 10), 
                fg=self.COLORS['text'], bg=bg, width=12).pack(side=tk.LEFT)
        
        # Hold
        hold_text = f"{hold_ms:.1f}" if hold_ms > 0 else "-"
        tk.Label(row, text=hold_text, font=('Segoe UI', 10), 
                fg=self.COLORS['text_dim'], bg=bg, width=12).pack(side=tk.LEFT)
        
        # VK Code
        tk.Label(row, text=str(event.vk_code), font=('Segoe UI', 10), 
                fg=self.COLORS['text_dim'], bg=bg, width=8).pack(side=tk.LEFT)
        
        # Scan Code
        tk.Label(row, text=str(event.scan_code), font=('Segoe UI', 10), 
                fg=self.COLORS['text_dim'], bg=bg, width=8).pack(side=tk.LEFT)
        
        # Auto scroll to bottom
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)
    
    def _update_stats(self):
        """Update statistics display."""
        self.events_label.config(text=f"Events: {len(self.events)}")
        
        if self.events:
            total_delay = sum(e.delay_ms for e in self.events)
            self.duration_label.config(text=f"Duration: {total_delay/1000:.2f}s")
            
            presses = len([e for e in self.events if e.event_type == "key_down"])
            releases = len([e for e in self.events if e.event_type == "key_up"])
            self.presses_label.config(text=f"Presses: {presses}")
            self.releases_label.config(text=f"Releases: {releases}")
        else:
            self.duration_label.config(text="Duration: 0.00s")
            self.presses_label.config(text="Presses: 0")
            self.releases_label.config(text="Releases: 0")
    
    def _get_key_name(self, vk_code: int) -> str:
        """Get key name from VK code."""
        return VK_CODE_NAMES.get(vk_code, f"0x{vk_code:02X}")
    
    def _install_hook(self):
        """Install low-level keyboard hook."""
        h_module = GetModuleHandleW(None)
        self.hook_handle = SetWindowsHookExW(WH_KEYBOARD_LL, self._hook_callback, h_module, 0)
        
        if self.hook_handle:
            self.status_indicator.config(text="● HOOK ACTIVE", fg=self.COLORS['accent_green'])
        else:
            self.status_indicator.config(text="● HOOK FAILED", fg=self.COLORS['accent_red'])
    
    def _uninstall_hook(self):
        """Uninstall keyboard hook."""
        if self.hook_handle:
            UnhookWindowsHookEx(self.hook_handle)
            self.hook_handle = None
    
    def _pump_messages(self):
        """Pump Windows messages for hook to work."""
        try:
            # Process pending messages
            msg = wintypes.MSG()
            while user32.PeekMessageW(byref(msg), None, 0, 0, 1):  # PM_REMOVE = 1
                user32.TranslateMessage(byref(msg))
                user32.DispatchMessageW(byref(msg))
        except:
            pass
        
        # Schedule next pump
        self.root.after(10, self._pump_messages)
    
    def _keyboard_hook_callback(self, nCode: int, wParam: wintypes.WPARAM,
                                 lParam: POINTER(KBDLLHOOKSTRUCT)) -> int:
        """Low-level keyboard hook callback."""
        if nCode >= 0:
            kb = lParam.contents
            vk_code = kb.vkCode
            scan_code = kb.scanCode
            
            is_keydown = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
            is_keyup = wParam in (WM_KEYUP, WM_SYSKEYUP)
            
            # Handle control keys
            if is_keydown:
                if vk_code == VK_F9:
                    self.root.after(0, self._toggle_recording)
                elif vk_code == VK_F10:
                    self.root.after(0, self._toggle_playback)
                elif vk_code == VK_F11:
                    self.root.after(0, self._save_macro)
            
            # Record events (exclude control keys)
            if self.is_recording and vk_code not in EXCLUDED_KEYS:
                self.root.after(0, lambda: self._record_event(vk_code, scan_code, is_keydown, is_keyup))
        
        return CallNextHookEx(self.hook_handle, nCode, wParam, lParam)
    
    def _record_event(self, vk_code: int, scan_code: int, is_keydown: bool, is_keyup: bool):
        """Record a keyboard event."""
        current_time = time.perf_counter()
        
        # Calculate delay
        if self.last_event_time == 0:
            delay_ms = 0
        else:
            delay_ms = (current_time - self.last_event_time) * 1000
        
        key_name = self._get_key_name(vk_code)
        
        # Track hold times
        hold_ms = 0
        if is_keydown:
            event_type = "key_down"
            self.key_press_times[vk_code] = current_time
        elif is_keyup:
            event_type = "key_up"
            if vk_code in self.key_press_times:
                hold_ms = (current_time - self.key_press_times[vk_code]) * 1000
                self.key_hold_times[key_name] = hold_ms
        else:
            return
        
        # Create event
        event = KeyEvent(
            event_type=event_type,
            key_name=key_name,
            vk_code=vk_code,
            scan_code=scan_code,
            timestamp=current_time,
            delay_ms=round(delay_ms, 3)
        )
        
        self.events.append(event)
        self.last_event_time = current_time
        
        # Update UI
        self._add_event_row(event, hold_ms)
        self._update_stats()
    
    def _toggle_recording(self):
        """Toggle recording state."""
        if self.is_playing:
            return
        
        if self.is_recording:
            self._stop_recording()
        else:
            self._start_recording()
    
    def _start_recording(self):
        """Start recording."""
        self.events = []
        self.key_press_times = {}
        self.key_hold_times = {}
        self.last_event_time = 0
        self.is_recording = True
        
        # Clear event list
        for widget in self.events_frame.winfo_children():
            widget.destroy()
        
        # Update UI
        self.record_btn.config(text="⏹️  STOP", bg=self.COLORS['accent_orange'])
        self._add_hover_effect(self.record_btn, self.COLORS['accent_orange'], '#b08800')
        self.status_indicator.config(text="● RECORDING", fg=self.COLORS['accent_red'])
        self._update_stats()
    
    def _stop_recording(self):
        """Stop recording."""
        self.is_recording = False
        
        # Update UI
        self.record_btn.config(text="🔴  RECORD", bg=self.COLORS['accent_red'])
        self._add_hover_effect(self.record_btn, self.COLORS['accent_red'], '#da3633')
        self.status_indicator.config(text="● READY", fg=self.COLORS['accent_green'])
    
    def _toggle_playback(self):
        """Toggle playback."""
        if self.is_recording:
            return
        
        if self.is_playing:
            self._stop_playback()
        else:
            self._start_playback()
    
    def _start_playback(self):
        """Start playback."""
        if not self.events:
            messagebox.showwarning("No Events", "No events recorded!")
            return
        
        self.is_playing = True
        self.stop_playback_flag = False
        
        self.play_btn.config(text="⏹️  STOP", bg=self.COLORS['accent_orange'])
        self._add_hover_effect(self.play_btn, self.COLORS['accent_orange'], '#b08800')
        self.status_indicator.config(text="● PLAYING", fg=self.COLORS['accent'])
        
        self.playback_thread = threading.Thread(target=self._playback_worker, daemon=True)
        self.playback_thread.start()
    
    def _playback_worker(self):
        """Playback worker thread."""
        try:
            delay = int(self.delay_var.get())
            time.sleep(delay / 1000)
        except:
            time.sleep(1)
        
        try:
            repeats = int(self.repeat_var.get())
        except:
            repeats = 1
        
        for _ in range(repeats):
            if self.stop_playback_flag:
                break
            
            for event in self.events:
                if self.stop_playback_flag:
                    break
                
                if event.delay_ms > 0:
                    time.sleep(event.delay_ms / 1000)
                
                self._send_key(event.vk_code, event.scan_code, event.event_type == "key_up")
        
        self.root.after(0, self._playback_finished)
    
    def _send_key(self, vk_code: int, scan_code: int, key_up: bool):
        """Send a key event using SendInput."""
        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [
                ("wVk", wintypes.WORD),
                ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]
        
        class INPUT(ctypes.Structure):
            _fields_ = [
                ("type", wintypes.DWORD),
                ("ki", KEYBDINPUT),
                ("padding", ctypes.c_ubyte * 8),
            ]
        
        KEYEVENTF_KEYUP = 0x0002
        KEYEVENTF_SCANCODE = 0x0008
        INPUT_KEYBOARD = 1
        
        flags = KEYEVENTF_SCANCODE
        if key_up:
            flags |= KEYEVENTF_KEYUP
        
        extra = ctypes.pointer(ctypes.c_ulong(0))
        ki = KEYBDINPUT(wVk=0, wScan=scan_code, dwFlags=flags, time=0, dwExtraInfo=extra)
        inp = INPUT(type=INPUT_KEYBOARD, ki=ki)
        
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    
    def _playback_finished(self):
        """Called when playback finishes."""
        self.is_playing = False
        self.play_btn.config(text="▶️  PLAY", bg=self.COLORS['accent_green'])
        self._add_hover_effect(self.play_btn, self.COLORS['accent_green'], '#2ea043')
        self.status_indicator.config(text="● READY", fg=self.COLORS['accent_green'])
    
    def _stop_playback(self):
        """Stop playback."""
        self.stop_playback_flag = True
        self._playback_finished()
    
    def _save_macro(self):
        """Save macro to file."""
        if not self.events:
            messagebox.showwarning("No Events", "No events to save!")
            return
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=f"macro_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        if filename:
            data = {
                "version": "2.0",
                "type": "low_level_gui",
                "created": datetime.now().isoformat(),
                "total_events": len(self.events),
                "events": [e.to_dict() for e in self.events]
            }
            
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            
            messagebox.showinfo("Saved", f"Macro saved!\n{len(self.events)} events")
    
    def _load_macro(self):
        """Load macro from file."""
        filename = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'r') as f:
                    data = json.load(f)
                
                self.events = [KeyEvent.from_dict(e) for e in data["events"]]
                
                # Clear and rebuild event list
                for widget in self.events_frame.winfo_children():
                    widget.destroy()
                
                for event in self.events:
                    self._add_event_row(event)
                
                self._update_stats()
                messagebox.showinfo("Loaded", f"Loaded {len(self.events)} events!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load: {e}")
    
    def _clear_events(self):
        """Clear all events."""
        self.events = []
        for widget in self.events_frame.winfo_children():
            widget.destroy()
        self._update_stats()
    
    def on_closing(self):
        """Handle window close."""
        self._uninstall_hook()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = ModernMacroRecorderGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
