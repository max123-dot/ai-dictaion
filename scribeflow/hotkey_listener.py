"""
Global hold-to-talk hotkey listener.

On Wayland: uses evdev to read /dev/input/event* directly (user must be in 'input' group).
On X11: falls back to pynput which uses Xlib.
"""
import os
import threading
from PyQt6.QtCore import QObject, pyqtSignal

# Map friendly names to evdev key codes (from linux/input-event-codes.h)
EVDEV_KEY_MAP = {
    "alt":   [56, 100],       # KEY_LEFTALT, KEY_RIGHTALT
    "ctrl":  [29, 97],        # KEY_LEFTCTRL, KEY_RIGHTCTRL
    "shift": [42, 54],        # KEY_LEFTSHIFT, KEY_RIGHTSHIFT
    "super": [125, 126],      # KEY_LEFTMETA, KEY_RIGHTMETA
    "f12":   [88],            # KEY_F12
    "f10":   [68],            # KEY_F10
    "space": [57],            # KEY_SPACE
}


class HotkeyListener(QObject):
    pressed_signal = pyqtSignal()
    released_signal = pyqtSignal()

    def __init__(self, target_key_name="alt"):
        super().__init__()
        self.target_key_name = target_key_name.lower()
        self.is_pressed = False
        self._thread = None
        self._running = False
        self._backend = None  # 'evdev' or 'pynput'

    def start(self):
        if self._thread is not None:
            return
        self._running = True

        # Try evdev first (works on Wayland and X11 when user is in 'input' group)
        if self._can_use_evdev():
            self._backend = "evdev"
            self._thread = threading.Thread(target=self._evdev_loop, daemon=True)
            self._thread.start()
            print("[HotkeyListener] Started with evdev backend (Wayland-compatible)")
        else:
            self._backend = "pynput"
            self._start_pynput()
            print("[HotkeyListener] Started with pynput backend (X11)")

    def stop(self):
        self._running = False
        if self._backend == "pynput" and hasattr(self, '_pynput_listener') and self._pynput_listener:
            self._pynput_listener.stop()
            self._pynput_listener = None
        self._thread = None

    def set_target_key(self, key_name: str):
        """Change hotkey at runtime. Restarts the listener so the new key takes effect."""
        key_name = (key_name or "").lower()
        if key_name == self.target_key_name and self._thread is not None:
            return
        self.target_key_name = key_name
        self.is_pressed = False
        # Restart backend thread with the new target key
        if self._backend == "pynput" and hasattr(self, '_pynput_listener') and self._pynput_listener:
            try:
                self._pynput_listener.stop()
            except Exception:
                pass
            self._pynput_listener = None
        self._thread = None
        if self._running:
            self._running = True
            if self._can_use_evdev():
                self._backend = "evdev"
                self._thread = threading.Thread(target=self._evdev_loop, daemon=True)
                self._thread.start()
                print(f"[HotkeyListener] Switched to '{key_name}' (evdev)")
            else:
                self._backend = "pynput"
                self._start_pynput()
                print(f"[HotkeyListener] Switched to '{key_name}' (pynput)")

    # --- evdev backend ---

    def _can_use_evdev(self) -> bool:
        try:
            import evdev
            devices = evdev.list_devices()
            if not devices:
                return False
            # Test that we can actually open at least one device
            dev = evdev.InputDevice(devices[0])
            dev.close()
            return True
        except Exception:
            return False

    def _open_keyboards(self, target_codes):
        """(Re)open all keyboard devices that have any of the target codes."""
        import evdev
        keyboards = []
        for path in evdev.list_devices():
            try:
                dev = evdev.InputDevice(path)
                caps = dev.capabilities(verbose=False)
                # EV_KEY = 1
                if 1 in caps:
                    key_caps = caps[1]
                    if any(code in key_caps for code in target_codes):
                        keyboards.append(dev)
                    else:
                        dev.close()
                else:
                    dev.close()
            except Exception:
                continue
        return keyboards

    def _evdev_loop(self):
        import evdev
        import select
        import time

        target_codes = set()
        for name, codes in EVDEV_KEY_MAP.items():
            if name == self.target_key_name:
                target_codes = set(codes)
                break

        if not target_codes:
            print(f"[HotkeyListener] Unknown key name '{self.target_key_name}', defaulting to Alt")
            target_codes = set(EVDEV_KEY_MAP["alt"])

        keyboards = self._open_keyboards(target_codes)
        if not keyboards:
            print("[HotkeyListener] No keyboard devices found via evdev!")

        if keyboards:
            print(f"[HotkeyListener] Monitoring {len(keyboards)} keyboard device(s) for key '{self.target_key_name}'")
        last_rescan = time.monotonic()

        while self._running:
            # Re-scan every 3s so hot-plugged keyboards / virtual devices get picked up
            now = time.monotonic()
            if now - last_rescan > 3.0:
                last_rescan = now
                try:
                    current_paths = {dev.path for dev in keyboards}
                    fresh = self._open_keyboards(target_codes)
                    fresh_paths = {dev.path for dev in fresh}
                    if fresh_paths != current_paths:
                        for dev in keyboards:
                            try:
                                dev.close()
                            except Exception:
                                pass
                        keyboards = fresh
                        print(f"[HotkeyListener] Re-scanned: monitoring {len(keyboards)} keyboard device(s)")
                    else:
                        for dev in fresh:  # duplicates of already-open devices
                            try:
                                dev.close()
                            except Exception:
                                pass
                except Exception:
                    pass

            if not keyboards:
                time.sleep(0.5)
                continue
            try:
                r, _, _ = select.select(keyboards, [], [], 0.2)
                for dev in r:
                    try:
                        for event in dev.read():
                            # event.type == 1 means EV_KEY
                            if event.type == 1 and event.code in target_codes:
                                if event.value == 1:  # Key down
                                    if not self.is_pressed:
                                        self.is_pressed = True
                                        self.pressed_signal.emit()
                                elif event.value == 0:  # Key up
                                    if self.is_pressed:
                                        self.is_pressed = False
                                        self.released_signal.emit()
                                # value == 2 is key repeat, ignore
                    except OSError:
                        # Device disconnected — drop it; rescan will heal the list
                        try:
                            dev.close()
                        except Exception:
                            pass
                        if dev in keyboards:
                            keyboards.remove(dev)
                    except Exception:
                        continue
            except Exception:
                continue

        for dev in keyboards:
            try:
                dev.close()
            except Exception:
                pass

    # --- pynput fallback (X11 only) ---

    def _start_pynput(self):
        from pynput import keyboard
        self._pynput_listener = keyboard.Listener(
            on_press=self._pynput_on_press,
            on_release=self._pynput_on_release
        )
        self._pynput_listener.start()
        self._thread = self._pynput_listener

    def _pynput_matches(self, key) -> bool:
        from pynput import keyboard as kb
        target = self.target_key_name
        if target == "alt":
            return key in (kb.Key.alt, kb.Key.alt_l, kb.Key.alt_r, kb.Key.alt_gr)
        elif target in ("ctrl", "control"):
            return key in (kb.Key.ctrl, kb.Key.ctrl_l, kb.Key.ctrl_r)
        elif target == "shift":
            return key in (kb.Key.shift, kb.Key.shift_l, kb.Key.shift_r)
        elif target == "space":
            return key == kb.Key.space
        elif target == "f12":
            return key == kb.Key.f12
        elif target == "f10":
            return key == kb.Key.f10
        elif target in ("super", "cmd"):
            return key in (kb.Key.cmd, kb.Key.cmd_l, kb.Key.cmd_r)
        try:
            if hasattr(key, 'char') and key.char:
                return key.char.lower() == target
        except Exception:
            pass
        return False

    def _pynput_on_press(self, key):
        if self._pynput_matches(key) and not self.is_pressed:
            self.is_pressed = True
            self.pressed_signal.emit()

    def _pynput_on_release(self, key):
        if self._pynput_matches(key) and self.is_pressed:
            self.is_pressed = False
            self.released_signal.emit()
