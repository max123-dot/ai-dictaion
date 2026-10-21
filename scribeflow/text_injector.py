"""
Pastes text at the active cursor position on Linux.

Strategy:
1. Copy text to clipboard (wl-copy for Wayland, xclip for X11).
2. Simulate Ctrl+V keystroke (ydotool for Wayland, xdotool for X11, pynput fallback).
"""
import os
import time
import shutil
import subprocess

class TextInjector:
    def __init__(self):
        self.session_type = os.environ.get("XDG_SESSION_TYPE", "x11").lower()
        self.has_wl_copy = shutil.which("wl-copy") is not None
        self.has_xclip = shutil.which("xclip") is not None
        self.has_ydotool = shutil.which("ydotool") is not None
        self.has_xdotool = shutil.which("xdotool") is not None
        self.has_wtype = shutil.which("wtype") is not None

    def inject_text(self, text: str):
        if not text or not text.strip():
            return

        print(f"[TextInjector] Pasting {len(text)} chars to active cursor ({self.session_type})...")

        # Re-detect helpers each time (user may install wtype/xdotool later)
        self.session_type = os.environ.get("XDG_SESSION_TYPE", "x11").lower()
        self.has_wl_copy = shutil.which("wl-copy") is not None
        self.has_xclip = shutil.which("xclip") is not None
        self.has_ydotool = shutil.which("ydotool") is not None
        self.has_xdotool = shutil.which("xdotool") is not None
        self.has_wtype = shutil.which("wtype") is not None

        # Step 1: Copy text to clipboard
        self._copy_to_clipboard(text)
        # Wayland needs a beat for wl-copy to publish before we hit Ctrl+V
        time.sleep(0.25 if self.session_type == "wayland" else 0.05)

        # Step 2: Simulate Ctrl+V keystroke
        self._simulate_paste()

    def _copy_to_clipboard(self, text: str):
        try:
            if self.session_type == "wayland" and self.has_wl_copy:
                proc = subprocess.Popen(["wl-copy"], stdin=subprocess.PIPE)
                proc.communicate(input=text.encode("utf-8"))
                return
        except Exception as e:
            print(f"[TextInjector] wl-copy failed: {e}")

        try:
            if self.has_xclip:
                proc = subprocess.Popen(
                    ["xclip", "-selection", "clipboard"],
                    stdin=subprocess.PIPE
                )
                proc.communicate(input=text.encode("utf-8"))
                return
        except Exception as e:
            print(f"[TextInjector] xclip failed: {e}")

        # Last resort: pyperclip
        try:
            import pyperclip
            pyperclip.copy(text)
        except Exception as e:
            print(f"[TextInjector] pyperclip failed: {e}")

    def _simulate_paste(self):
        # Wayland: prefer ydotool, then wtype
        if self.session_type == "wayland":
            if self.has_ydotool:
                try:
                    # ydotool key: ctrl = 29, v = 47
                    subprocess.run(["ydotool", "key", "29:1", "47:1", "47:0", "29:0"], check=False)
                    return
                except Exception as e:
                    print(f"[TextInjector] ydotool failed: {e}")

            if self.has_wtype:
                try:
                    subprocess.run(["wtype", "-M", "ctrl", "-k", "v", "-m", "ctrl"], check=False)
                    return
                except Exception as e:
                    print(f"[TextInjector] wtype failed: {e}")

        # X11: prefer xdotool
        if self.has_xdotool:
            try:
                subprocess.run(["xdotool", "key", "ctrl+v"], check=False)
                return
            except Exception as e:
                print(f"[TextInjector] xdotool failed: {e}")

        # Fallback: pynput (works on X11, may fail on Wayland)
        try:
            from pynput.keyboard import Controller, Key
            kb = Controller()
            with kb.pressed(Key.ctrl):
                kb.press('v')
                kb.release('v')
        except Exception as e:
            print(f"[TextInjector] pynput fallback failed: {e}")
            print("[TextInjector] Text is in your clipboard — paste manually with Ctrl+V")
