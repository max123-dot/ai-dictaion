from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor
from PyQt6.QtCore import pyqtSignal, QObject

def create_default_tray_icon() -> QIcon:
    """Creates a sleek micropone status icon dynamically for the system tray."""
    pixmap = QPixmap(32, 32)
    pixmap.fill(QColor(0, 0, 0, 0)) # Transparent background
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    
    # Circle background
    painter.setBrush(QColor(99, 102, 241)) # Indigo
    painter.setPen(QColor(255, 255, 255, 100))
    painter.drawEllipse(2, 2, 28, 28)
    
    # Mic capsule inside
    painter.setBrush(QColor(255, 255, 255))
    painter.setPen(QColor(255, 255, 255))
    painter.drawRoundedRect(12, 8, 8, 12, 4, 4)
    
    # Mic base arc
    painter.drawArc(9, 12, 14, 10, 0, -180 * 16)
    painter.drawLine(16, 22, 16, 25)
    
    painter.end()
    return QIcon(pixmap)

class TrayIcon(QObject):
    toggle_cleanup_signal = pyqtSignal(bool)
    show_history_signal = pyqtSignal()
    show_settings_signal = pyqtSignal()
    show_panel_signal = pyqtSignal()
    quit_signal = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tray = QSystemTrayIcon(parent)
        self.tray.setIcon(create_default_tray_icon())
        self.tray.setToolTip("Maxflowz - Hold 'Alt' to Dictate")

        self.menu = QMenu()

        # Header title
        title_action = self.menu.addAction("🎙️ Maxflowz")
        title_action.setEnabled(False)

        self.menu.addSeparator()

        # Clean up toggle
        self.cleanup_action = self.menu.addAction("Clean up my speech")
        self.cleanup_action.setCheckable(True)
        self.cleanup_action.setChecked(True)
        self.cleanup_action.triggered.connect(self._on_cleanup_toggled)

        self.menu.addSeparator()

        # History action
        history_action = self.menu.addAction("📜 Dictation History")
        history_action.triggered.connect(self.show_history_signal.emit)

        # Settings action
        settings_action = self.menu.addAction("⚙️ Settings")
        settings_action.triggered.connect(self.show_settings_signal.emit)

        # Control panel (hidden by default — Whispr-Flow style pill UI)
        panel_action = self.menu.addAction("🎛️ Show Control Panel")
        panel_action.triggered.connect(self.show_panel_signal.emit)

        self.menu.addSeparator()

        # Quit action
        quit_action = self.menu.addAction("❌ Quit Maxflowz")
        quit_action.triggered.connect(self.quit_signal.emit)

        self.tray.setContextMenu(self.menu)
        self.tray.show()

    def _on_cleanup_toggled(self, checked: bool):
        self.toggle_cleanup_signal.emit(checked)
