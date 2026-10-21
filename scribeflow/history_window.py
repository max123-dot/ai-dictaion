import pyperclip
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QCheckBox, QLineEdit, QFrame, QMessageBox
)

class HistoryWindow(QWidget):
    def __init__(self, history_manager):
        super().__init__()
        self.history_manager = history_manager
        self.show_raw = False

        self.setWindowTitle("Maxflowz - Dictation History")
        self.resize(750, 520)
        self.setStyleSheet("""
            QWidget {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', Sans-Serif;
            }
            QLineEdit {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 8px 12px;
                color: #f8fafc;
            }
            QListWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 6px;
            }
            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2563eb;
            }
            QCheckBox {
                font-size: 13px;
                font-weight: bold;
                color: #94a3b8;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
        """)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Header bar
        header_layout = QHBoxLayout()
        title_label = QLabel("📜 Dictation History")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #f1f5f9;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        # Toggle raw vs cleaned
        self.raw_toggle = QCheckBox("Show Raw Speech (Uncleaned)")
        self.raw_toggle.toggled.connect(self._on_toggle_raw)
        header_layout.addWidget(self.raw_toggle)

        layout.addLayout(header_layout)

        # Search bar & Clear button layout
        controls_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search past dictations...")
        self.search_input.textChanged.connect(self.refresh_list)
        controls_layout.addWidget(self.search_input)

        clear_btn = QPushButton("Clear History")
        clear_btn.setStyleSheet("background-color: #ef4444; font-size: 12px;")
        clear_btn.clicked.connect(self._clear_history)
        controls_layout.addWidget(clear_btn)

        layout.addLayout(controls_layout)

        # History List
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        self.refresh_list()

    def _on_toggle_raw(self, checked: bool):
        self.show_raw = checked
        self.refresh_list()

    def refresh_list(self):
        self.list_widget.clear()
        query = self.search_input.text().lower().strip()
        entries = self.history_manager.entries

        for entry in entries:
            raw = entry.get("raw_text", "")
            cleaned = entry.get("cleaned_text", "")
            timestamp = entry.get("timestamp", "")
            was_cleaned = entry.get("was_cleaned", True)

            display_text = raw if self.show_raw else cleaned
            if not display_text:
                display_text = raw

            if query and query not in display_text.lower():
                continue

            # Card widget item
            item_widget = QFrame()
            item_widget.setStyleSheet("""
                QFrame {
                    background-color: #0f172a;
                    border: 1px solid #334155;
                    border-radius: 8px;
                    margin-bottom: 4px;
                    padding: 8px;
                }
            """)
            card_layout = QVBoxLayout(item_widget)

            # Metadata header line
            meta_layout = QHBoxLayout()
            time_lbl = QLabel(f"⏱️ {timestamp}")
            time_lbl.setStyleSheet("color: #64748b; font-size: 11px;")
            meta_layout.addWidget(time_lbl)

            badge_lbl = QLabel("Cleaned" if (was_cleaned and not self.show_raw) else "Raw")
            badge_color = "#10b981" if (was_cleaned and not self.show_raw) else "#f59e0b"
            badge_lbl.setStyleSheet(f"background-color: {badge_color}; color: white; border-radius: 4px; padding: 2px 6px; font-size: 10px; font-weight: bold;")
            meta_layout.addWidget(badge_lbl)

            meta_layout.addStretch()

            copy_btn = QPushButton("Copy")
            copy_btn.setStyleSheet("font-size: 11px; padding: 4px 8px;")
            copy_btn.clicked.connect(lambda _, t=display_text: pyperclip.copy(t))
            meta_layout.addWidget(copy_btn)

            card_layout.addLayout(meta_layout)

            # Text body
            text_lbl = QLabel(display_text)
            text_lbl.setWordWrap(True)
            text_lbl.setStyleSheet("font-size: 14px; color: #e2e8f0; margin-top: 4px;")
            card_layout.addWidget(text_lbl)

            list_item = QListWidgetItem(self.list_widget)
            list_item.setSizeHint(item_widget.sizeHint())
            self.list_widget.addItem(list_item)
            self.list_widget.setItemWidget(list_item, item_widget)

    def _clear_history(self):
        reply = QMessageBox.question(
            self, "Clear History", "Are you sure you want to clear all dictation history?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.history_manager.clear_history()
            self.refresh_list()
