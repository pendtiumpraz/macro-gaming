"""
Macro Recorder - Keyboard Activity Recorder with Precise Timing
================================================================
Records keyboard events (key press & release) with millisecond precision.
Designed for in-game use with low-level input hooks.

Controls:
- F9: Start/Stop Recording
- F10: Playback recorded macro
- F11: Save macro to file
- F12: Load macro from file
- ESC: Exit program

Author: Macro Recorder
"""

import time
import json
import os
import threading
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from enum import Enum

try:
    import keyboard
except ImportError:
    print("Installing keyboard module...")
    os.system("pip install keyboard")
    import keyboard

try:
    import ctypes
    from ctypes import wintypes
except ImportError:
    pass


class EventType(Enum):
    KEY_DOWN = "key_down"
    KEY_UP = "key_up"


@dataclass
class KeyEvent:
    """Represents a single keyboard event with timing information."""
    event_type: str  # "key_down" or "key_up"
    key_name: str    # Name of the key
    scan_code: int   # Scan code for the key
    timestamp: float # Unix timestamp in seconds (high precision)
    delay_ms: float  # Delay from previous event in milliseconds
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'KeyEvent':
        return cls(**data)


class MacroRecorder:
    """
    High-precision keyboard macro recorder.
    Records key press and release events with millisecond timing.
    """
    
    def __init__(self):
        self.events: List[KeyEvent] = []
        self.is_recording: bool = False
        self.is_playing: bool = False
        self.start_time: float = 0
        self.last_event_time: float = 0
        self.playback_thread: Optional[threading.Thread] = None
        self.stop_playback_flag: bool = False
        
        # Statistics
        self.key_hold_times: Dict[str, float] = {}  # Track key hold durations
        self.key_press_times: Dict[str, float] = {}  # When each key was pressed
        
        # Setup hotkeys
        self._setup_hotkeys()
        
        print("=" * 60)
        print("       MACRO RECORDER - Keyboard Activity Logger")
        print("=" * 60)
        print("\n📋 CONTROLS:")
        print("   F9  : Start/Stop Recording")
        print("   F10 : Playback recorded macro")
        print("   F11 : Save macro to file")
        print("   F12 : Load macro from file")
        print("   ESC : Exit program")
        print("\n" + "=" * 60)
        print("Ready! Press F9 to start recording...\n")
    
    def _setup_hotkeys(self):
        """Setup global hotkeys for controlling the recorder."""
        keyboard.on_press_key('f9', lambda _: self.toggle_recording(), suppress=False)
        keyboard.on_press_key('f10', lambda _: self.toggle_playback(), suppress=False)
        keyboard.on_press_key('f11', lambda _: self.save_macro(), suppress=False)
        keyboard.on_press_key('f12', lambda _: self.load_macro(), suppress=False)
    
    def _on_key_event(self, event: keyboard.KeyboardEvent):
        """Handle keyboard events during recording."""
        if not self.is_recording:
            return
        
        # Skip hotkey keys
        if event.name in ['f9', 'f10', 'f11', 'f12', 'esc']:
            return
        
        current_time = time.perf_counter()
        
        # Calculate delay from last event
        if self.last_event_time == 0:
            delay_ms = 0
        else:
            delay_ms = (current_time - self.last_event_time) * 1000
        
        # Determine event type
        event_type = EventType.KEY_DOWN.value if event.event_type == keyboard.KEY_DOWN else EventType.KEY_UP.value
        
        # Track key hold times
        if event_type == EventType.KEY_DOWN.value:
            self.key_press_times[event.name] = current_time
        elif event_type == EventType.KEY_UP.value:
            if event.name in self.key_press_times:
                hold_time = (current_time - self.key_press_times[event.name]) * 1000
                self.key_hold_times[event.name] = hold_time
        
        # Create event record
        key_event = KeyEvent(
            event_type=event_type,
            key_name=event.name,
            scan_code=event.scan_code,
            timestamp=current_time,
            delay_ms=round(delay_ms, 3)
        )
        
        self.events.append(key_event)
        self.last_event_time = current_time
        
        # Print event info
        event_symbol = "⬇️" if event_type == EventType.KEY_DOWN.value else "⬆️"
        hold_info = ""
        if event_type == EventType.KEY_UP.value and event.name in self.key_hold_times:
            hold_info = f" (held: {self.key_hold_times[event.name]:.1f}ms)"
        
        print(f"  {event_symbol} [{event.name:>12}] | Delay: {delay_ms:>8.2f}ms | Scan: {event.scan_code:>3}{hold_info}")
    
    def toggle_recording(self):
        """Toggle recording state."""
        if self.is_playing:
            print("⚠️  Cannot record while playing!")
            return
        
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()
    
    def start_recording(self):
        """Start recording keyboard events."""
        self.events = []
        self.key_hold_times = {}
        self.key_press_times = {}
        self.is_recording = True
        self.start_time = time.perf_counter()
        self.last_event_time = 0
        
        # Hook keyboard events
        keyboard.hook(self._on_key_event)
        
        print("\n🔴 RECORDING STARTED!")
        print("-" * 50)
        print("   Event Type    |    Key    |   Delay   | Scan Code")
        print("-" * 50)
    
    def stop_recording(self):
        """Stop recording and show statistics."""
        self.is_recording = False
        keyboard.unhook_all()
        self._setup_hotkeys()  # Re-setup hotkeys after unhooking
        
        total_time = (time.perf_counter() - self.start_time) * 1000 if self.start_time > 0 else 0
        
        print("-" * 50)
        print("⏹️  RECORDING STOPPED!")
        print("\n📊 RECORDING STATISTICS:")
        print(f"   Total events: {len(self.events)}")
        print(f"   Total duration: {total_time:.2f}ms ({total_time/1000:.2f}s)")
        
        if self.events:
            key_down_events = [e for e in self.events if e.event_type == EventType.KEY_DOWN.value]
            key_up_events = [e for e in self.events if e.event_type == EventType.KEY_UP.value]
            print(f"   Key presses: {len(key_down_events)}")
            print(f"   Key releases: {len(key_up_events)}")
            
            if self.key_hold_times:
                avg_hold = sum(self.key_hold_times.values()) / len(self.key_hold_times)
                max_hold_key = max(self.key_hold_times, key=self.key_hold_times.get)
                min_hold_key = min(self.key_hold_times, key=self.key_hold_times.get)
                print(f"\n   Average key hold time: {avg_hold:.2f}ms")
                print(f"   Longest hold: [{max_hold_key}] = {self.key_hold_times[max_hold_key]:.2f}ms")
                print(f"   Shortest hold: [{min_hold_key}] = {self.key_hold_times[min_hold_key]:.2f}ms")
        
        print("\n" + "=" * 60)
        print("Press F10 to playback, F11 to save, or F9 to record again")
        print("=" * 60 + "\n")
    
    def toggle_playback(self):
        """Toggle playback state."""
        if self.is_recording:
            print("⚠️  Cannot playback while recording!")
            return
        
        if self.is_playing:
            self.stop_playback()
        else:
            self.start_playback()
    
    def start_playback(self):
        """Start playing back recorded macro."""
        if not self.events:
            print("⚠️  No events recorded! Record something first.")
            return
        
        if self.is_playing:
            return
        
        self.is_playing = True
        self.stop_playback_flag = False
        
        print("\n▶️  PLAYBACK STARTING in 1 second...")
        print("   (Press F10 again to stop)")
        time.sleep(1)
        
        self.playback_thread = threading.Thread(target=self._playback_worker)
        self.playback_thread.start()
    
    def _playback_worker(self):
        """Worker thread for playback."""
        print("\n🎮 PLAYING MACRO...")
        print("-" * 50)
        
        for i, event in enumerate(self.events):
            if self.stop_playback_flag:
                break
            
            # Wait for the delay
            if event.delay_ms > 0:
                time.sleep(event.delay_ms / 1000)
            
            # Execute the key event
            try:
                if event.event_type == EventType.KEY_DOWN.value:
                    keyboard.press(event.scan_code)
                    print(f"  ⬇️ [{event.key_name:>12}] pressed")
                else:
                    keyboard.release(event.scan_code)
                    print(f"  ⬆️ [{event.key_name:>12}] released")
            except Exception as e:
                print(f"  ⚠️ Error playing [{event.key_name}]: {e}")
        
        print("-" * 50)
        print("✅ PLAYBACK COMPLETE!")
        print("=" * 60 + "\n")
        self.is_playing = False
    
    def stop_playback(self):
        """Stop playback."""
        self.stop_playback_flag = True
        if self.playback_thread:
            self.playback_thread.join(timeout=1)
        self.is_playing = False
        print("\n⏹️  PLAYBACK STOPPED!")
    
    def save_macro(self):
        """Save recorded macro to file."""
        if not self.events:
            print("⚠️  No events to save!")
            return
        
        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"macro_{timestamp}.json"
        filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
        
        # Convert events to serializable format
        data = {
            "version": "1.0",
            "created": datetime.now().isoformat(),
            "total_events": len(self.events),
            "events": [e.to_dict() for e in self.events]
        }
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            print(f"\n💾 MACRO SAVED: {filename}")
            print(f"   Location: {filepath}")
            print(f"   Events: {len(self.events)}")
        except Exception as e:
            print(f"⚠️  Error saving macro: {e}")
    
    def load_macro(self):
        """Load macro from file."""
        macro_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Find all macro files
        macro_files = [f for f in os.listdir(macro_dir) if f.startswith("macro_") and f.endswith(".json")]
        
        if not macro_files:
            print("⚠️  No macro files found!")
            return
        
        print("\n📂 AVAILABLE MACROS:")
        for i, f in enumerate(macro_files, 1):
            print(f"   {i}. {f}")
        
        # Load the most recent one
        latest_file = sorted(macro_files)[-1]
        filepath = os.path.join(macro_dir, latest_file)
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.events = [KeyEvent.from_dict(e) for e in data["events"]]
            
            print(f"\n📥 MACRO LOADED: {latest_file}")
            print(f"   Events: {len(self.events)}")
            print(f"   Created: {data.get('created', 'Unknown')}")
            print("\n   Press F10 to playback the loaded macro!")
        except Exception as e:
            print(f"⚠️  Error loading macro: {e}")
    
    def run(self):
        """Main run loop."""
        try:
            print("Macro Recorder is running...")
            print("Press ESC to exit.\n")
            keyboard.wait('esc')
        except KeyboardInterrupt:
            pass
        finally:
            print("\n👋 Goodbye!")
            keyboard.unhook_all()


def main():
    """Main entry point."""
    # Check for admin privileges (recommended for game input)
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        if not is_admin:
            print("⚠️  TIP: Run as Administrator for better game compatibility!")
            print("")
    except:
        pass
    
    recorder = MacroRecorder()
    recorder.run()


if __name__ == "__main__":
    main()
