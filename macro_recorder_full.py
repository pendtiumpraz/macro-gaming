"""
Macro Recorder - Keyboard + Mouse Low Level Version
====================================================
Records keyboard AND mouse events with precise timing.
Uses Windows low-level hooks for game compatibility.

Controls:
- NUMPAD 1: Start/Stop Recording
- NUMPAD 2: Playback recorded macro
- NUMPAD 3: Save macro to file
- ESC: Exit program

MUST RUN AS ADMINISTRATOR for game compatibility!
"""

import ctypes
from ctypes import wintypes, CFUNCTYPE, POINTER, c_int, byref, c_short
import time
import json
import os
import threading
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Union

# Windows API constants
WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14

# Keyboard messages
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

# Mouse messages
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_MOUSEWHEEL = 0x020A

# Virtual key codes for control keys (Numpad 1, 2, 3)
VK_NUMPAD1 = 0x61    # Numpad 1 - Start/Stop Recording
VK_NUMPAD2 = 0x62    # Numpad 2 - Playback
VK_NUMPAD3 = 0x63    # Numpad 3 - Save macro
VK_ESCAPE = 0x1B     # ESC - Exit

# Keys to exclude from recording
VK_ALT = 0x12
VK_TAB = 0x09
VK_LALT = 0xA4
VK_RALT = 0xA5
VK_LWIN = 0x5B
VK_RWIN = 0x5C

EXCLUDED_KEYS = {VK_NUMPAD1, VK_NUMPAD2, VK_NUMPAD3, VK_ESCAPE, VK_ALT, VK_TAB, VK_LALT, VK_RALT, VK_LWIN, VK_RWIN}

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

class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]

# Hook callback types
HOOKPROC_KB = CFUNCTYPE(c_int, c_int, wintypes.WPARAM, POINTER(KBDLLHOOKSTRUCT))
HOOKPROC_MOUSE = CFUNCTYPE(c_int, c_int, wintypes.WPARAM, POINTER(MSLLHOOKSTRUCT))

# Windows API
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

SetWindowsHookExW = user32.SetWindowsHookExW
UnhookWindowsHookEx = user32.UnhookWindowsHookEx
CallNextHookEx = user32.CallNextHookEx
GetMessageW = user32.GetMessageW
TranslateMessage = user32.TranslateMessage
DispatchMessageW = user32.DispatchMessageW
PostQuitMessage = user32.PostQuitMessage
GetModuleHandleW = kernel32.GetModuleHandleW
GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
GetModuleHandleW.restype = wintypes.HMODULE


@dataclass
class InputEvent:
    """Represents a keyboard or mouse event."""
    input_type: str      # "keyboard" or "mouse"
    event_type: str      # "key_down", "key_up", "mouse_down", "mouse_up", "scroll"
    key_name: str        # Key name or mouse button name
    vk_code: int         # Virtual key code (for keyboard) or button id (for mouse)
    scan_code: int       # Scan code (keyboard) or scroll amount (mouse wheel)
    timestamp: float     # High precision timestamp
    delay_ms: float      # Delay from previous event
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'InputEvent':
        return cls(**data)


class MacroRecorderWithMouse:
    """
    Keyboard + Mouse macro recorder using Windows low-level hooks.
    Records key presses, mouse clicks, and scroll wheel.
    """
    
    def __init__(self):
        self.events: List[InputEvent] = []
        self.is_recording = False
        self.is_playing = False
        self.last_event_time = 0.0
        self.start_time = 0.0
        self.key_press_times: Dict[int, float] = {}
        self.mouse_press_times: Dict[str, float] = {}
        
        self.kb_hook_handle = None
        self.mouse_hook_handle = None
        self.running = True
        
        self.playback_thread: Optional[threading.Thread] = None
        self.stop_playback_flag = False
        
        # Keep callback references
        self._kb_callback = HOOKPROC_KB(self._keyboard_hook_callback)
        self._mouse_callback = HOOKPROC_MOUSE(self._mouse_hook_callback)
        
        self._print_header()
    
    def _print_header(self):
        """Print program header."""
        print("=" * 65)
        print("   MACRO RECORDER - Keyboard + Mouse (Low Level Hooks)")
        print("=" * 65)
        print("\n⚠️  IMPORTANT: Run as Administrator for game compatibility!")
        print("\n📋 CONTROLS (works in-game!):")
        print("   NUMPAD 1 : Start/Stop Recording")
        print("   NUMPAD 2 : Playback recorded macro")
        print("   NUMPAD 3 : Save macro to file")
        print("   ESC      : Exit program")
        print("\n🎮 RECORDS:")
        print("   • Keyboard: All key press & release with timing")
        print("   • Mouse: Left/Right/Middle click")
        print("   • Scroll: Mouse wheel up/down with scroll amount")
        print("\n" + "=" * 65)
        print("Ready! Press NUMPAD 1 to start recording...\n")
    
    def _get_key_name(self, vk_code: int) -> str:
        """Get key name from VK code."""
        return VK_CODE_NAMES.get(vk_code, f"Key_{vk_code}")
    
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
                if vk_code == VK_NUMPAD1:
                    threading.Thread(target=self._toggle_recording, daemon=True).start()
                elif vk_code == VK_NUMPAD2:
                    threading.Thread(target=self._toggle_playback, daemon=True).start()
                elif vk_code == VK_NUMPAD3:
                    threading.Thread(target=self._save_macro, daemon=True).start()
                elif vk_code == VK_ESCAPE:
                    self.running = False
                    PostQuitMessage(0)
            
            # Record keyboard events
            if self.is_recording and vk_code not in EXCLUDED_KEYS:
                self._record_keyboard_event(vk_code, scan_code, is_keydown, is_keyup)
        
        return CallNextHookEx(self.kb_hook_handle, nCode, wParam, lParam)
    
    def _mouse_hook_callback(self, nCode: int, wParam: wintypes.WPARAM,
                              lParam: POINTER(MSLLHOOKSTRUCT)) -> int:
        """Low-level mouse hook callback."""
        if nCode >= 0 and self.is_recording:
            mouse = lParam.contents
            
            # Mouse buttons
            if wParam == WM_LBUTTONDOWN:
                self._record_mouse_event("left", "mouse_down", 0)
            elif wParam == WM_LBUTTONUP:
                self._record_mouse_event("left", "mouse_up", 0)
            elif wParam == WM_RBUTTONDOWN:
                self._record_mouse_event("right", "mouse_down", 0)
            elif wParam == WM_RBUTTONUP:
                self._record_mouse_event("right", "mouse_up", 0)
            elif wParam == WM_MBUTTONDOWN:
                self._record_mouse_event("middle", "mouse_down", 0)
            elif wParam == WM_MBUTTONUP:
                self._record_mouse_event("middle", "mouse_up", 0)
            
            # Mouse wheel
            elif wParam == WM_MOUSEWHEEL:
                # Get scroll amount (high word of mouseData, signed)
                scroll_delta = c_short(mouse.mouseData >> 16).value
                scroll_direction = "scroll_up" if scroll_delta > 0 else "scroll_down"
                scroll_amount = abs(scroll_delta) // 120  # 120 = one notch
                self._record_mouse_event(scroll_direction, "scroll", scroll_amount)
        
        return CallNextHookEx(self.mouse_hook_handle, nCode, wParam, lParam)
    
    def _record_keyboard_event(self, vk_code: int, scan_code: int, is_keydown: bool, is_keyup: bool):
        """Record a keyboard event."""
        current_time = time.perf_counter()
        
        # Calculate delay
        delay_ms = 0 if self.last_event_time == 0 else (current_time - self.last_event_time) * 1000
        
        key_name = self._get_key_name(vk_code)
        
        # Track hold time
        hold_info = ""
        if is_keydown:
            event_type = "key_down"
            self.key_press_times[vk_code] = current_time
        elif is_keyup:
            event_type = "key_up"
            if vk_code in self.key_press_times:
                hold_time = (current_time - self.key_press_times[vk_code]) * 1000
                hold_info = f" (held: {hold_time:.0f}ms)"
        else:
            return
        
        event = InputEvent(
            input_type="keyboard",
            event_type=event_type,
            key_name=key_name,
            vk_code=vk_code,
            scan_code=scan_code,
            timestamp=current_time,
            delay_ms=round(delay_ms, 3)
        )
        
        self.events.append(event)
        self.last_event_time = current_time
        
        # Print
        symbol = "⬇️ " if is_keydown else "⬆️ "
        print(f"  {symbol} ⌨️  [{key_name:>10}] | Delay: {delay_ms:>7.1f}ms{hold_info}")
    
    def _record_mouse_event(self, button: str, event_type: str, scroll_amount: int):
        """Record a mouse event."""
        current_time = time.perf_counter()
        
        # Calculate delay
        delay_ms = 0 if self.last_event_time == 0 else (current_time - self.last_event_time) * 1000
        
        # Track hold time for clicks
        hold_info = ""
        if event_type == "mouse_down":
            self.mouse_press_times[button] = current_time
        elif event_type == "mouse_up":
            if button in self.mouse_press_times:
                hold_time = (current_time - self.mouse_press_times[button]) * 1000
                hold_info = f" (held: {hold_time:.0f}ms)"
        
        event = InputEvent(
            input_type="mouse",
            event_type=event_type,
            key_name=button,
            vk_code=0,
            scan_code=scroll_amount,  # Store scroll amount in scan_code field
            timestamp=current_time,
            delay_ms=round(delay_ms, 3)
        )
        
        self.events.append(event)
        self.last_event_time = current_time
        
        # Print
        if event_type == "scroll":
            direction = "↑" if "up" in button else "↓"
            print(f"  🔃 🖱️  [Scroll {direction} x{scroll_amount}] | Delay: {delay_ms:>7.1f}ms")
        else:
            symbol = "⬇️ " if event_type == "mouse_down" else "⬆️ "
            btn_name = button.capitalize()
            print(f"  {symbol} 🖱️  [{btn_name:>10}] | Delay: {delay_ms:>7.1f}ms{hold_info}")
    
    def _toggle_recording(self):
        """Toggle recording."""
        if self.is_playing:
            print("⚠️  Cannot record while playing!")
            return
        
        if self.is_recording:
            self._stop_recording()
        else:
            self._start_recording()
    
    def _start_recording(self):
        """Start recording."""
        self.events = []
        self.key_press_times = {}
        self.mouse_press_times = {}
        self.is_recording = True
        self.start_time = time.perf_counter()
        self.last_event_time = 0
        
        print("\n🔴 RECORDING STARTED!")
        print("-" * 50)
    
    def _stop_recording(self):
        """Stop recording."""
        self.is_recording = False
        total_time = (time.perf_counter() - self.start_time) * 1000 if self.start_time > 0 else 0
        
        print("-" * 50)
        print("⏹️  RECORDING STOPPED!")
        print(f"\n📊 STATISTICS:")
        print(f"   Total events: {len(self.events)}")
        print(f"   Duration: {total_time:.0f}ms ({total_time/1000:.2f}s)")
        
        if self.events:
            kb_events = [e for e in self.events if e.input_type == "keyboard"]
            mouse_events = [e for e in self.events if e.input_type == "mouse"]
            scroll_events = [e for e in self.events if e.event_type == "scroll"]
            
            print(f"   Keyboard events: {len(kb_events)}")
            print(f"   Mouse clicks: {len(mouse_events) - len(scroll_events)}")
            print(f"   Scroll events: {len(scroll_events)}")
        
        print("\n" + "=" * 65)
        print("Press NUMPAD 2 to playback, NUMPAD 3 to save")
        print("=" * 65 + "\n")
    
    def _toggle_playback(self):
        """Toggle playback."""
        if self.is_recording:
            print("⚠️  Cannot playback while recording!")
            return
        
        if self.is_playing:
            self._stop_playback()
        else:
            self._start_playback()
    
    def _start_playback(self):
        """Start playback."""
        if not self.events:
            print("⚠️  No events recorded!")
            return
        
        self.is_playing = True
        self.stop_playback_flag = False
        
        print("\n▶️  PLAYBACK STARTING in 1 second...")
        print("   (Press NUMPAD 2 to stop)")
        
        self.playback_thread = threading.Thread(target=self._playback_worker, daemon=True)
        self.playback_thread.start()
    
    def _playback_worker(self):
        """Playback events."""
        time.sleep(1)
        
        print("\n🎮 PLAYING MACRO...")
        print("-" * 40)
        
        for event in self.events:
            if self.stop_playback_flag:
                break
            
            # Wait for delay
            if event.delay_ms > 0:
                time.sleep(event.delay_ms / 1000)
            
            try:
                if event.input_type == "keyboard":
                    self._send_key(event.vk_code, event.scan_code, event.event_type == "key_up")
                    symbol = "⬇️" if event.event_type == "key_down" else "⬆️"
                    print(f"  {symbol} ⌨️  [{event.key_name}] sent")
                
                elif event.input_type == "mouse":
                    if event.event_type == "scroll":
                        self._send_scroll(event.key_name, event.scan_code)
                        direction = "↑" if "up" in event.key_name else "↓"
                        print(f"  🔃 🖱️  [Scroll {direction} x{event.scan_code}] sent")
                    else:
                        self._send_mouse_click(event.key_name, event.event_type == "mouse_up")
                        symbol = "⬇️" if event.event_type == "mouse_down" else "⬆️"
                        print(f"  {symbol} 🖱️  [{event.key_name}] sent")
            
            except Exception as e:
                print(f"  ⚠️ Error: {e}")
        
        print("-" * 40)
        print("✅ PLAYBACK COMPLETE!")
        self.is_playing = False
    
    def _send_key(self, vk_code: int, scan_code: int, key_up: bool):
        """Send keyboard input."""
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
    
    def _send_mouse_click(self, button: str, button_up: bool):
        """Send mouse click."""
        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", wintypes.LONG),
                ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]
        
        class INPUT(ctypes.Structure):
            _fields_ = [
                ("type", wintypes.DWORD),
                ("mi", MOUSEINPUT),
                ("padding", ctypes.c_ubyte * 8),
            ]
        
        INPUT_MOUSE = 0
        MOUSEEVENTF_LEFTDOWN = 0x0002
        MOUSEEVENTF_LEFTUP = 0x0004
        MOUSEEVENTF_RIGHTDOWN = 0x0008
        MOUSEEVENTF_RIGHTUP = 0x0010
        MOUSEEVENTF_MIDDLEDOWN = 0x0020
        MOUSEEVENTF_MIDDLEUP = 0x0040
        
        if button == "left":
            flags = MOUSEEVENTF_LEFTUP if button_up else MOUSEEVENTF_LEFTDOWN
        elif button == "right":
            flags = MOUSEEVENTF_RIGHTUP if button_up else MOUSEEVENTF_RIGHTDOWN
        elif button == "middle":
            flags = MOUSEEVENTF_MIDDLEUP if button_up else MOUSEEVENTF_MIDDLEDOWN
        else:
            return
        
        extra = ctypes.pointer(ctypes.c_ulong(0))
        mi = MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=flags, time=0, dwExtraInfo=extra)
        inp = INPUT(type=INPUT_MOUSE, mi=mi)
        
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    
    def _send_scroll(self, direction: str, amount: int):
        """Send mouse scroll."""
        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", wintypes.LONG),
                ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]
        
        class INPUT(ctypes.Structure):
            _fields_ = [
                ("type", wintypes.DWORD),
                ("mi", MOUSEINPUT),
                ("padding", ctypes.c_ubyte * 8),
            ]
        
        INPUT_MOUSE = 0
        MOUSEEVENTF_WHEEL = 0x0800
        
        # 120 = one scroll notch
        scroll_amount = amount * 120
        if "down" in direction:
            scroll_amount = -scroll_amount
        
        extra = ctypes.pointer(ctypes.c_ulong(0))
        mi = MOUSEINPUT(dx=0, dy=0, mouseData=scroll_amount, dwFlags=MOUSEEVENTF_WHEEL, time=0, dwExtraInfo=extra)
        inp = INPUT(type=INPUT_MOUSE, mi=mi)
        
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    
    def _stop_playback(self):
        """Stop playback."""
        self.stop_playback_flag = True
        self.is_playing = False
        print("\n⏹️  PLAYBACK STOPPED!")
    
    def _save_macro(self):
        """Save macro to file."""
        if not self.events:
            print("⚠️  No events to save!")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"macro_{timestamp}.json"
        filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
        
        data = {
            "version": "3.0",
            "type": "keyboard_mouse",
            "created": datetime.now().isoformat(),
            "total_events": len(self.events),
            "events": [e.to_dict() for e in self.events]
        }
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            print(f"\n💾 SAVED: {filename}")
            print(f"   Events: {len(self.events)}")
        except Exception as e:
            print(f"⚠️  Error saving: {e}")
    
    def install_hooks(self):
        """Install keyboard and mouse hooks."""
        h_module = GetModuleHandleW(None)
        
        # Keyboard hook
        self.kb_hook_handle = SetWindowsHookExW(WH_KEYBOARD_LL, self._kb_callback, h_module, 0)
        if self.kb_hook_handle:
            print("✅ Keyboard hook installed")
        else:
            print("❌ Failed to install keyboard hook")
        
        # Mouse hook
        self.mouse_hook_handle = SetWindowsHookExW(WH_MOUSE_LL, self._mouse_callback, h_module, 0)
        if self.mouse_hook_handle:
            print("✅ Mouse hook installed")
        else:
            print("❌ Failed to install mouse hook")
    
    def uninstall_hooks(self):
        """Uninstall hooks."""
        if self.kb_hook_handle:
            UnhookWindowsHookEx(self.kb_hook_handle)
        if self.mouse_hook_handle:
            UnhookWindowsHookEx(self.mouse_hook_handle)
    
    def run(self):
        """Main loop."""
        try:
            self.install_hooks()
            
            # Message loop
            msg = wintypes.MSG()
            while self.running:
                ret = GetMessageW(byref(msg), None, 0, 0)
                if ret == 0 or ret == -1:
                    break
                TranslateMessage(byref(msg))
                DispatchMessageW(byref(msg))
        
        except KeyboardInterrupt:
            pass
        finally:
            self.uninstall_hooks()
            print("\n👋 Goodbye!")


def check_admin():
    """Check admin status."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def main():
    if not check_admin():
        print("=" * 65)
        print("⚠️  WARNING: Not running as Administrator!")
        print("   Right-click PowerShell → 'Run as Administrator'")
        print("=" * 65)
        print("\nContinuing anyway...\n")
    
    recorder = MacroRecorderWithMouse()
    recorder.run()


if __name__ == "__main__":
    main()
