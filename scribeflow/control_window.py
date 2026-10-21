from PyQt6.QtCore import pyqtSignal, QObject, Qt
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton


class ControlWindow(QWidget):
    """Always-visible fallback control panel.

    Guarantees the app is usable even when the system tray is hidden
    (common on GNOME Wayland) or the global hotkey can't grab a key.
    The big mic button works exactly like the hotkey: press-and-HOLD
    to record, release to transcribe + paste at the cursor.
    """

    hold_started = pyqtSignal()
    hold_released = pyqtSignal()
    show_history = pyqtSignal()
    show_settings = pyqtSignal()

    def __init__(self, hotkey_name: str = "F12"):
        super().__init__()
        self.setWindowTitle("Maxflowz")
        self.resize(320, 220)
        self.setStyleSheet("""
            QWidget { background-color: #0f172a; color: #f8fafc; font-family: 'Segoe UI', Sans-Serif; }
            QPushButton {
                background-color: #3b82f6; color: white; border: none;
                border-radius: 10px; padding: 10px 14px; font-weight: bold; font-size: 14px;
            }
            QPushButton:hover { background-color: #2563eb; }
            QPushButton:pressed { background-color: #ef4444; }
            #micButton { font-size: 18px; padding: 18px; border-radius: 14px; }
            #statusLabel { color: #94a3b8; font-size: 12px; }
            #hotkeyLabel { color: #60a5fa; font-size: 12px; font-weight: bold; }
        """)
        self._init_ui(hotkey_name)

    def _init_ui(self, hotkey_name: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)

        title = QLabel("🎙️ Maxflowz")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        self.hotkey_label = QLabel(f"Hold {hotkey_name} anywhere — or hold the button below")
        self.hotkey_label.setObjectName("hotkeyLabel")
        self.hotkey_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hotkey_label.setWordWrap(True)
        layout.addWidget(self.hotkey_label)

        self.mic_button = QPushButton("🎤 HOLD TO DICTATE")
        self.mic_button.setObjectName("micButton")
        self.mic_button.pressed.connect(self.hold_started.emit)
        self.mic_button.released.connect(self.hold_released.emit)
        layout.addWidget(self.mic_button)

        self.status_label = QLabel("Ready.")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        row = QHBoxLayout()
        hist_btn = QPushButton("📜 History")
        hist_btn.setStyleSheet("font-size: 12px;")
        hist_btn.clicked.connect(self.show_history.emit)
        row.addWidget(hist_btn)
        sett_btn = QPushButton("⚙️ Settings")
        sett_btn.setStyleSheet("font-size: 12px; background-color: #475569;")
        sett_btn.clicked.connect(self.show_settings.emit)
        row.addWidget(sett_btn)
        layout.addLayout(row)

    def set_hotkey_name(self, name: str):
        self.hotkey_label.setText(f"Hold {name} anywhere — or hold the button below")

    def set_status(self, text: str):
        self.status_label.setText(text)
