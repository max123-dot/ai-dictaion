import time
import requests
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QComboBox, QLineEdit, QMessageBox, QGroupBox, QApplication
)

class SettingsWindow(QWidget):
    def __init__(self, text_cleaner, stt_engine, hotkey_listener, audio_recorder=None, save_callback=None):
        super().__init__()
        self.text_cleaner = text_cleaner
        self.stt_engine = stt_engine
        self.hotkey_listener = hotkey_listener
        self.audio_recorder = audio_recorder
        self.save_callback = save_callback

        self.setWindowTitle("Maxflowz - Settings")
        self.resize(650, 580)
        self.setStyleSheet("""
            QWidget {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', Sans-Serif;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #334155;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
                color: #60a5fa;
            }
            QLineEdit, QComboBox, QTextEdit {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 6px 10px;
                color: #f8fafc;
            }
            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2563eb;
            }
        """)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        title_lbl = QLabel("⚙️ Application Settings")
        title_lbl.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title_lbl)

        # 1. Hotkey & Models Group
        config_group = QGroupBox("Keybindings & Speech Models")
        cfg_layout = QVBoxLayout(config_group)
        # Hotkey choice
        hk_layout = QHBoxLayout()
        hk_layout.addWidget(QLabel("Hold-to-Talk Hotkey:"))
        self.hotkey_combo = QComboBox()
        self.hotkey_combo.addItems(["Alt", "Ctrl", "Shift", "Super", "F12", "Space"])
        self.hotkey_combo.setCurrentText(self.hotkey_listener.target_key_name.capitalize())
        hk_layout.addWidget(self.hotkey_combo)
        cfg_layout.addLayout(hk_layout)

        # Whisper Model choice
        stt_layout = QHBoxLayout()
        stt_layout.addWidget(QLabel("Local Speech-to-Text Model:"))
        self.stt_combo = QComboBox()
        self.stt_combo.addItems(["tiny.en", "base.en", "small.en"])
        self.stt_combo.setCurrentText(self.stt_engine.model_size)
        stt_layout.addWidget(self.stt_combo)
        cfg_layout.addLayout(stt_layout)

        # Ollama Model choice
        ollama_layout = QHBoxLayout()
        ollama_layout.addWidget(QLabel("Local Ollama LLM Model:"))
        self.ollama_input = QLineEdit(self.text_cleaner.model_name)
        ollama_layout.addWidget(self.ollama_input)

        check_ollama_btn = QPushButton("Test Ollama Connection")
        check_ollama_btn.setStyleSheet("font-size: 11px; padding: 6px 10px; background-color: #475569;")
        check_ollama_btn.clicked.connect(self._test_ollama)
        ollama_layout.addWidget(check_ollama_btn)

        cfg_layout.addLayout(ollama_layout)

        # Microphone device choice + self-test
        mic_layout = QHBoxLayout()
        mic_layout.addWidget(QLabel("Microphone:"))
        self.mic_combo = QComboBox()
        self.mic_combo.addItem("System default", None)
        if self.audio_recorder is not None:
            for dev_id, label in self.audio_recorder.list_input_devices():
                self.mic_combo.addItem(label, dev_id)
            current_name = self.audio_recorder.current_device_name(
                self.audio_recorder.device
            )
            if current_name:
                for i in range(self.mic_combo.count()):
                    if (self.mic_combo.itemText(i) or "").startswith(current_name):
                        self.mic_combo.setCurrentIndex(i)
                        break
        mic_layout.addWidget(self.mic_combo)

        self.mic_test_btn = QPushButton("🎤 Test microphone (3s)")
        self.mic_test_btn.setStyleSheet("font-size: 11px; padding: 6px 10px; background-color: #475569;")
        self.mic_test_btn.clicked.connect(self._test_mic)
        mic_layout.addWidget(self.mic_test_btn)

        cfg_layout.addLayout(mic_layout)
        layout.addWidget(config_group)

        # 2. Customizable System Cleanup Instructions
        prompt_group = QGroupBox("Customizable Speech Cleanup System Prompt")
        p_layout = QVBoxLayout(prompt_group)
        p_layout.addWidget(QLabel("Instructions sent to the local model to refine raw speech transcripts:"))

        self.prompt_edit = QTextEdit()
        self.prompt_edit.setPlainText(self.text_cleaner.system_instructions)
        p_layout.addWidget(self.prompt_edit)

        layout.addWidget(prompt_group)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        reset_btn = QPushButton("Reset Prompt to Default")
        reset_btn.setStyleSheet("background-color: #64748b;")
        reset_btn.clicked.connect(self._reset_prompt)
        btn_layout.addWidget(reset_btn)

        btn_layout.addStretch()

        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _test_ollama(self):
        try:
            resp = requests.get(f"{self.text_cleaner.ollama_url}/api/tags", timeout=3)
            if resp.status_code == 200:
                models = [m.get("name") for m in resp.json().get("models", [])]
                QMessageBox.information(
                    self, "Ollama Connection",
                    f"✅ Ollama server is running!\nInstalled models: {', '.join(models) if models else 'None'}"
                )
                return
        except Exception:
            pass
        QMessageBox.warning(
            self, "Ollama Connection",
            "⚠️ Local Ollama server is not running on port 11434.\nMaxflowz will use its built-in offline speech cleaner fallback."
        )

    def _test_mic(self):
        if self.audio_recorder is None:
            return
        self.mic_test_btn.setEnabled(False)
        self.mic_test_btn.setText("🔴 Recording 3s — speak now…")
        QApplication.processEvents()
        self.audio_recorder.start_recording()
        if not self.audio_recorder.is_recording:
            self.mic_test_btn.setEnabled(True)
            self.mic_test_btn.setText("🎤 Test microphone (3s)")
            QMessageBox.warning(self, "Microphone", "⚠️ Could not open the microphone.")
            return
        end = time.time() + 3.0
        while time.time() < end:
            QApplication.processEvents()
            time.sleep(0.05)
        wav_path = self.audio_recorder.stop_recording()
        stats = self.audio_recorder.last_stats
        self.mic_test_btn.setEnabled(True)
        self.mic_test_btn.setText("🎤 Test microphone (3s)")
        if not wav_path:
            QMessageBox.warning(self, "Microphone", "⚠️ No audio captured.")
            return
        dur, peak, rms = stats["duration_sec"], stats["peak"], stats["rms"]
        heard = self.stt_engine.transcribe(wav_path)
        verdict = "✅ Mic is working!" if heard else "⚠️ Nothing recognized"
        hint = ""
        if not heard:
            if rms < 100:
                hint = "\nThe mic captured silence — try another Microphone above."
            elif dur < 1.0:
                hint = "\nRecording was very short — speak a full sentence."
        QMessageBox.information(
            self, "Microphone test",
            f"{verdict}\nCaptured {dur:.1f}s (peak={peak}, level={rms:.0f})."
            f"\nHeard: “{heard or '(nothing)'}”{hint}"
        )

    def _reset_prompt(self):
        from .text_cleaner import DEFAULT_SYSTEM_INSTRUCTIONS
        self.prompt_edit.setPlainText(DEFAULT_SYSTEM_INSTRUCTIONS)

    def _save_settings(self):
        new_hk = self.hotkey_combo.currentText().lower()
        new_stt = self.stt_combo.currentText()
        new_ollama = self.ollama_input.text().strip()
        new_prompt = self.prompt_edit.toPlainText().strip()

        # Route hotkey change through set_target_key so the listener restarts.
        if hasattr(self.hotkey_listener, "set_target_key"):
            self.hotkey_listener.set_target_key(new_hk)
        else:
            self.hotkey_listener.target_key_name = new_hk
        self.stt_engine.set_model_size(new_stt)
        self.text_cleaner.model_name = new_ollama
        self.text_cleaner.system_instructions = new_prompt

        if self.audio_recorder is not None:
            dev_id = self.mic_combo.currentData()
            self.audio_recorder.device = dev_id
            self.audio_recorder.device_name = self.audio_recorder.current_device_name(dev_id)

        if self.save_callback:
            self.save_callback()

        QMessageBox.information(self, "Settings Saved", "✅ Settings updated successfully!")
        self.close()
