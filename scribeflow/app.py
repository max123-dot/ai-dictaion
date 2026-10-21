import json
import os
import sys
from PyQt6.QtCore import QObject, QThread, pyqtSignal, Qt
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

from .audio_recorder import AudioRecorder
from .stt_engine import STTEngine
from .text_cleaner import TextCleaner
from .hotkey_listener import HotkeyListener
from .text_injector import TextInjector
from .history_manager import HistoryManager
from .waveform_overlay import WaveformOverlay
from .tray_icon import TrayIcon
from .history_window import HistoryWindow
from .settings_window import SettingsWindow
from .control_window import ControlWindow

SETTINGS_FILE = os.path.expanduser("~/.config/scribeflow/settings.json")
DEFAULT_HOTKEY = "alt"  # Hold Alt to dictate (Whispr-Flow style)
PREVIOUS_DEFAULT_HOTKEY = "f12"  # one-time migration: never user-chosen, just the old default


def load_settings() -> dict:
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        print(f"[Maxflowz] Could not load settings: {e}")
    return {}


def save_settings(data: dict):
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"[Maxflowz] Could not save settings: {e}")


class TranscriptionWorker(QThread):
    finished_signal = pyqtSignal(str, str)  # raw_text, cleaned_text

    def __init__(self, stt_engine, text_cleaner, wav_path):
        super().__init__()
        self.stt_engine = stt_engine
        self.text_cleaner = text_cleaner
        self.wav_path = wav_path

    def run(self):
        if not self.wav_path:
            self.finished_signal.emit("", "")
            return

        raw_text = self.stt_engine.transcribe(self.wav_path)
        if not raw_text or not raw_text.strip():
            self.finished_signal.emit("", "")
            return

        cleaned_text = self.text_cleaner.clean_text(raw_text)
        self.finished_signal.emit(raw_text, cleaned_text)


class MaxflowzApp(QObject):
    def __init__(self, qapp):
        super().__init__()
        self.qapp = qapp
        saved = load_settings()
        hotkey_name = saved.get("hotkey", DEFAULT_HOTKEY)
        if hotkey_name == PREVIOUS_DEFAULT_HOTKEY:
            # The old default was set automatically during setup, never chosen
            # by the user — migrate to the new default.
            hotkey_name = DEFAULT_HOTKEY

        # Initialize Services
        self.history_manager = HistoryManager()
        self.audio_recorder = AudioRecorder()
        self.audio_recorder.device = AudioRecorder.resolve_device(saved.get("audio_device"))
        self.audio_recorder.device_name = AudioRecorder.current_device_name(
            self.audio_recorder.device
        ) or saved.get("audio_device")
        self.stt_engine = STTEngine()
        self.text_cleaner = TextCleaner()
        self.hotkey_listener = HotkeyListener(target_key_name=hotkey_name)
        self.text_injector = TextInjector()

        # Apply saved settings
        if saved.get("stt_model"):
            self.stt_engine.set_model_size(saved["stt_model"])
        if saved.get("ollama_model"):
            self.text_cleaner.model_name = saved["ollama_model"]
        if saved.get("prompt"):
            self.text_cleaner.system_instructions = saved["prompt"]
        if "cleanup_enabled" in saved:
            self.text_cleaner.enabled = bool(saved["cleanup_enabled"])

        # Initialize UI Components
        self.waveform_overlay = WaveformOverlay()
        self.control_window = ControlWindow(
            hotkey_name=self.hotkey_listener.target_key_name.upper()
        )
        # Tray may not exist on GNOME Wayland — control window is the fallback
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = TrayIcon()
            self.tray_icon.cleanup_action.setChecked(self.text_cleaner.enabled)
            self.tray_icon.tray.setToolTip(
                f"Maxflowz - Hold '{self.hotkey_listener.target_key_name.upper()}' to Dictate"
            )
        else:
            self.tray_icon = None
            print("[Maxflowz] No system tray detected — using control window.")

        self.history_window = None
        self.settings_window = None

        self._workers = []  # in-flight TranscriptionWorkers (never GC a running QThread)
        self._recording = False

        self._connect_signals()
        # Whispr-Flow style: no panel on screen. Hold the hotkey and only the
        # mic pill appears. The panel stays available via the tray menu.
        print(f"🚀 Maxflowz is running! Hold '{self.hotkey_listener.target_key_name.upper()}' to dictate.")

    def _connect_signals(self):
        # Audio level metering to waveform UI
        self.audio_recorder.level_signal.connect(self.waveform_overlay.set_audio_level)

        # Hotkey press & release (global)
        self.hotkey_listener.pressed_signal.connect(self._on_hold_started)
        self.hotkey_listener.released_signal.connect(self._on_hold_released)

        # Control-window hold-to-talk button (manual fallback)
        self.control_window.hold_started.connect(self._on_hold_started)
        self.control_window.hold_released.connect(self._on_hold_released)
        self.control_window.show_history.connect(self.show_history_window)
        self.control_window.show_settings.connect(self.show_settings_window)

        # System Tray Menu Actions (if tray exists)
        if self.tray_icon is not None:
            self.tray_icon.toggle_cleanup_signal.connect(self._on_toggle_cleanup)
            self.tray_icon.show_history_signal.connect(self.show_history_window)
            self.tray_icon.show_settings_signal.connect(self.show_settings_window)
            self.tray_icon.show_panel_signal.connect(self.show_panel)
            self.tray_icon.quit_signal.connect(self.qapp.quit)
            self.tray_icon.tray.activated.connect(self._on_tray_activated)

        self.qapp.aboutToQuit.connect(self.hotkey_listener.stop)

        # Start Hotkey Listener
        self.hotkey_listener.start()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.control_window.show()
            self.control_window.raise_()
            self.control_window.activateWindow()

    # --- Recording lifecycle (shared by hotkey + hold button) ---

    def _on_hold_started(self):
        if self._recording or self.audio_recorder.is_recording:
            return
        self._recording = True
        print("[Maxflowz] Hold started -> Recording...")
        self.control_window.set_status("🔴 Recording… release to transcribe.")
        self.waveform_overlay.show_overlay("Listening...")
        self.audio_recorder.start_recording()
        if not self.audio_recorder.is_recording:
            self._recording = False
            self.waveform_overlay.hide_overlay()
            self.control_window.set_status("⚠️ Mic failed — check Settings > Audio.")
            print("[Maxflowz] ERROR: microphone did not start. Check mic permissions/device.")

    def _on_hold_released(self):
        if not self._recording:
            return
        self._recording = False
        print("[Maxflowz] Released -> Processing audio...")
        self.control_window.set_status("⏳ Transcribing…")
        self.waveform_overlay.hide_overlay()
        wav_path = self.audio_recorder.stop_recording()

        if not wav_path:
            print("[Maxflowz] No audio captured.")
            self.control_window.set_status("Ready. (No audio captured)")
            return

        # Process transcription in background worker thread.
        # Tracked in a list so a second dictation can't garbage-collect
        # (and abort) a worker that is still transcribing.
        worker = TranscriptionWorker(self.stt_engine, self.text_cleaner, wav_path)
        worker.audio_stats = dict(self.audio_recorder.last_stats)
        worker.finished_signal.connect(self._on_transcription_finished)
        worker.finished.connect(lambda: self._retire_worker(worker))
        self._workers.append(worker)
        worker.start()

    def _retire_worker(self, worker):
        if worker in self._workers:
            self._workers.remove(worker)
        worker.deleteLater()

    def _on_transcription_finished(self, raw_text: str, cleaned_text: str):
        worker = self.sender()
        stats = getattr(worker, "audio_stats", {}) or {}
        dur = stats.get("duration_sec", 0.0)
        rms = stats.get("rms", 0.0)
        if not raw_text:
            print("[Maxflowz] Empty transcription result.")
            if dur < 0.8:
                self.control_window.set_status(
                    f"Ready. (Only {dur:.1f}s captured — hold the key longer while speaking)"
                )
            elif rms < 100:
                self.control_window.set_status(
                    "Ready. (Mic captured silence — check Settings → Microphone)"
                )
            else:
                self.control_window.set_status("Ready. (Nothing heard — try again)")
            return

        was_cleaned = self.text_cleaner.enabled and (cleaned_text != raw_text)
        final_pasted_text = cleaned_text if self.text_cleaner.enabled else raw_text

        print(f"[Maxflowz] Raw: '{raw_text}'")
        print(f"[Maxflowz] Final: '{final_pasted_text}'")

        # 1. Save to History
        self.history_manager.add_entry(raw_text, cleaned_text, was_cleaned)
        if self.history_window and self.history_window.isVisible():
            self.history_window.refresh_list()

        # 2. Paste at Cursor
        self.text_injector.inject_text(final_pasted_text)
        self.control_window.set_status(f"✅ Pasted: {final_pasted_text[:80]}")
        self.waveform_overlay.flash_message("Pasted ✓")

    def _on_toggle_cleanup(self, enabled: bool):
        self.text_cleaner.enabled = enabled
        self._persist()
        print(f"[Maxflowz] Clean up my speech: {'ON' if enabled else 'OFF'}")

    def _persist(self):
        save_settings({
            "hotkey": self.hotkey_listener.target_key_name,
            "stt_model": self.stt_engine.model_size,
            "ollama_model": self.text_cleaner.model_name,
            "prompt": self.text_cleaner.system_instructions,
            "cleanup_enabled": self.text_cleaner.enabled,
            "audio_device": getattr(self.audio_recorder, "device_name", None),
        })

    def _on_settings_saved(self):
        # Hotkey change requires listener restart to take effect
        new_hk = self.settings_window.hotkey_combo.currentText().lower()
        if new_hk != self.hotkey_listener.target_key_name:
            self.hotkey_listener.set_target_key(new_hk)
            self.control_window.set_hotkey_name(new_hk.upper())
            if self.tray_icon is not None:
                self.tray_icon.tray.setToolTip(
                    f"Maxflowz - Hold '{new_hk.upper()}' to Dictate"
                )
        if self.tray_icon is not None:
            self.tray_icon.cleanup_action.setChecked(self.text_cleaner.enabled)
        self._persist()

    def show_panel(self):
        self.control_window.show()
        self.control_window.raise_()
        self.control_window.activateWindow()

    def show_history_window(self):
        if self.history_window is None:
            self.history_window = HistoryWindow(self.history_manager)
        self.history_window.show()
        self.history_window.raise_()
        self.history_window.activateWindow()

    def show_settings_window(self):
        if self.settings_window is None:
            self.settings_window = SettingsWindow(
                self.text_cleaner, self.stt_engine, self.hotkey_listener,
                audio_recorder=self.audio_recorder,
                save_callback=self._on_settings_saved,
            )
        # Refresh widgets with current live values (hotkey may have changed)
        try:
            self.settings_window.hotkey_combo.setCurrentText(
                self.hotkey_listener.target_key_name.capitalize()
            )
            self.settings_window.stt_combo.setCurrentText(self.stt_engine.model_size)
            self.settings_window.ollama_input.setText(self.text_cleaner.model_name)
            self.settings_window.prompt_edit.setPlainText(
                self.text_cleaner.system_instructions
            )
            current_name = self.audio_recorder.current_device_name(
                self.audio_recorder.device
            )
            combo = self.settings_window.mic_combo
            combo.setCurrentIndex(0)  # System default
            if current_name:
                for i in range(combo.count()):
                    if (combo.itemText(i) or "").startswith(current_name):
                        combo.setCurrentIndex(i)
                        break
        except Exception:
            pass
        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()


def main():
    qapp = QApplication(sys.argv)
    qapp.setQuitOnLastWindowClosed(False)

    app = MaxflowzApp(qapp)
    print(f"🚀 Maxflowz is running! Hold '{app.hotkey_listener.target_key_name.upper()}' to dictate.")
    sys.exit(qapp.exec())


if __name__ == "__main__":
    main()
