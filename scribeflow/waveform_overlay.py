import math
import random
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QColor, QPainter, QBrush, QPen, QLinearGradient, QFont
from PyQt6.QtWidgets import QWidget, QApplication

class WaveformOverlay(QWidget):
    def __init__(self):
        super().__init__()
        # Set frameless, stays on top, tool window (doesn't steal focus)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self.setFixedSize(220, 70)
        self.current_level = 0.0
        self.target_level = 0.0
        self.status_text = "Listening..."
        self.num_bars = 14
        self.bar_heights = [0.1] * self.num_bars

        # Animation timer
        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(30) # ~33 fps
        self.anim_timer.timeout.connect(self._update_animation)

    def set_audio_level(self, level: float):
        self.target_level = level

    def show_overlay(self, status_text: str = "Listening..."):
        self.status_text = status_text
        # Position in bottom-right corner of screen
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = geo.x() + geo.width() - self.width() - 24
            y = geo.y() + geo.height() - self.height() - 48
            self.move(x, y)
        self.show()
        self.anim_timer.start()

    def flash_message(self, text: str, ms: int = 1500):
        """Show a brief status message (e.g. 'Pasted ✓') then auto-hide."""
        self.show_overlay(status_text=text)
        QTimer.singleShot(ms, self.hide_overlay)

    def hide_overlay(self):
        self.anim_timer.stop()
        self.hide()

    def _update_animation(self):
        # Smooth interpolation
        self.current_level += (self.target_level - self.current_level) * 0.3
        
        # Calculate bar heights with wave variation
        for i in range(self.num_bars):
            variation = random.uniform(0.6, 1.2) if self.current_level > 0.05 else 0.1
            bar_val = self.current_level * variation
            self.bar_heights[i] += (bar_val - self.bar_heights[i]) * 0.4

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw dark glassmorphic rounded background card
        bg_rect = QRectF(0, 0, self.width(), self.height())
        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
        painter.setBrush(QBrush(QColor(20, 24, 38, 220)))
        painter.drawRoundedRect(bg_rect, 16, 16)

        # Draw red "Listening..." pulsing dot
        dot_color = QColor(255, 75, 75, 240)
        painter.setBrush(QBrush(dot_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(16, 28, 12, 12)

        # Draw "Listening..." text label
        painter.setPen(QColor(230, 235, 245))
        font = QFont("Sans Serif", 9, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(34, 38, self.status_text)

        # Draw animated bars on right side
        bar_area_x = 110
        bar_area_w = 95
        max_bar_h = 36
        center_y = self.height() / 2

        bar_width = 3.5
        spacing = (bar_area_w - (self.num_bars * bar_width)) / (self.num_bars - 1)

        gradient = QLinearGradient(0, center_y - max_bar_h/2, 0, center_y + max_bar_h/2)
        gradient.setColorAt(0.0, QColor(99, 102, 241)) # Purple/Indigo
        gradient.setColorAt(1.0, QColor(236, 72, 153)) # Pink

        painter.setBrush(QBrush(gradient))

        for i, val in enumerate(self.bar_heights):
            h = max(4.0, val * max_bar_h)
            bx = bar_area_x + i * (bar_width + spacing)
            by = center_y - (h / 2.0)
            bar_rect = QRectF(bx, by, bar_width, h)
            painter.drawRoundedRect(bar_rect, 2, 2)
