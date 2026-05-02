import logging
import math
import sys

from PySide6.QtCore import (
    QPropertyAnimation,
    QEasingCurve,
    QRect,
    QTimer,
    Qt,
    Signal,
    Slot,
    Property,
    QPoint,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsDropShadowEffect,
    QLabel,
    QVBoxLayout,
    QWidget,
)

log = logging.getLogger(__name__)


class OrbWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(60, 60)
        self._pulse = 0.0
        self._status = "idle"
        self._phase = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

    def set_status(self, status: str):
        self._status = status

    def _tick(self):
        self._phase += 0.05
        if self._status == "listening":
            self._pulse = 0.5 + 0.5 * math.sin(self._phase * 3)
        elif self._status == "processing":
            self._pulse = 0.3 + 0.7 * abs(math.sin(self._phase * 5))
        elif self._status == "speaking":
            self._pulse = 0.4 + 0.6 * abs(math.sin(self._phase * 4))
        else:
            self._pulse = 0.15 + 0.1 * math.sin(self._phase)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx, cy = self.width() / 2, self.height() / 2
        base_r = 18
        r = base_r + self._pulse * 6

        colors = {
            "idle": (QColor(60, 140, 255), QColor(20, 60, 120)),
            "listening": (QColor(0, 220, 255), QColor(0, 100, 200)),
            "processing": (QColor(255, 180, 0), QColor(200, 100, 0)),
            "speaking": (QColor(0, 255, 140), QColor(0, 160, 80)),
        }
        inner, outer = colors.get(self._status, colors["idle"])

        glow = QRadialGradient(cx, cy, r + 10)
        glow.setColorAt(0, QColor(inner.red(), inner.green(), inner.blue(), 80))
        glow.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(glow))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPoint(int(cx), int(cy)), int(r + 10), int(r + 10))

        gradient = QRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 1.5)
        gradient.setColorAt(0, inner)
        gradient.setColorAt(1, outer)
        painter.setBrush(QBrush(gradient))
        painter.setPen(QPen(QColor(255, 255, 255, 40), 1))
        painter.drawEllipse(QPoint(int(cx), int(cy)), int(r), int(r))

        painter.end()


class WaveformWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(30)
        self._bars = [0.0] * 32
        self._active = False
        self._phase = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def set_active(self, active: bool):
        self._active = active

    def _tick(self):
        self._phase += 0.15
        if self._active:
            for i in range(len(self._bars)):
                self._bars[i] = 0.2 + 0.8 * abs(math.sin(self._phase + i * 0.4))
        else:
            for i in range(len(self._bars)):
                self._bars[i] = max(0, self._bars[i] - 0.05)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        bar_w = max(2, w / len(self._bars) - 1)
        spacing = w / len(self._bars)

        for i, level in enumerate(self._bars):
            bar_h = max(2, level * h * 0.8)
            x = i * spacing
            y = (h - bar_h) / 2

            color = QColor(0, 200, 255, int(150 + level * 105))
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(int(x), int(y), int(bar_w), int(bar_h), 1, 1)

        painter.end()


class OverlayWindow(QWidget):
    status_changed = Signal(str)
    subtitle_changed = Signal(str)

    def __init__(self, config=None):
        super().__init__()
        self._config = config
        self._setup_window()
        self._setup_ui()

        self.status_changed.connect(self._on_status_changed)
        self.subtitle_changed.connect(self._on_subtitle_changed)

    def _setup_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        width = 380 if not self._config else self._config.get("ui.overlay.width", 380)
        height = 110 if not self._config else self._config.get("ui.overlay.height", 110)
        self.setFixedSize(width, height)

        screen = QApplication.primaryScreen().geometry()
        x = screen.width() - width - 20
        y = screen.height() - height - 60
        self.move(x, y)

    def _setup_ui(self):
        self._container = QWidget(self)
        self._container.setGeometry(0, 0, self.width(), self.height())
        self._container.setStyleSheet("""
            QWidget {
                background-color: rgba(15, 15, 25, 220);
                border-radius: 16px;
                border: 1px solid rgba(80, 180, 255, 60);
            }
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 150, 255, 80))
        shadow.setOffset(0, 0)
        self._container.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(4)

        top_row = QWidget()
        top_layout = QVBoxLayout(top_row)
        top_layout.setContentsMargins(0, 0, 0, 0)

        self._orb = OrbWidget()
        top_layout.addWidget(self._orb, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(top_row)

        self._waveform = WaveformWidget()
        layout.addWidget(self._waveform)

        self._subtitle = QLabel("")
        self._subtitle.setFont(QFont("Segoe UI", 9))
        self._subtitle.setStyleSheet("color: rgba(200, 220, 255, 200); background: transparent; border: none;")
        self._subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._subtitle.setWordWrap(True)
        self._subtitle.setMaximumHeight(30)
        layout.addWidget(self._subtitle)

    def handle_event(self, event_type: str, data):
        if event_type == "status":
            self.status_changed.emit(data)
        elif event_type == "subtitle":
            self.subtitle_changed.emit(data)

    @Slot(str)
    def _on_status_changed(self, status: str):
        self._orb.set_status(status)
        self._waveform.set_active(status in ("listening", "speaking"))

    @Slot(str)
    def _on_subtitle_changed(self, text: str):
        display = text if len(text) <= 80 else text[:77] + "..."
        self._subtitle.setText(display)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.pos()
            event.accept()

    def mouseMoveEvent(self, event):
        if hasattr(self, "_drag_pos") and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
