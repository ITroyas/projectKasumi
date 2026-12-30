from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QRadialGradient, QScreen
from PySide6.QtWidgets import QWidget


class Laser(QWidget):
    """Track local mouse events on Wayland, or use a click-through dot."""

    stop_requested = Signal()

    def __init__(self, overlay: bool = False):
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        if not overlay:
            flags |= Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        super().__init__(None, flags)
        self.overlay = overlay
        self._dot: QPoint | None = None
        self.setAttribute(Qt.WA_TranslucentBackground)
        if overlay:
            self.setMouseTracking(True)
            self.setFocusPolicy(Qt.StrongFocus)
        else:
            self.setAttribute(Qt.WA_ShowWithoutActivating)
            self.setFixedSize(25, 25)

    def start_overlay(self, screen: QScreen) -> None:
        self._dot = None
        self.setScreen(screen)
        self.setGeometry(screen.availableGeometry())
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus()

    def follow(self, point: QPoint) -> None:
        position = point - self.rect().center()
        if self.pos() != position:
            self.move(position)
        if not self.isVisible():
            self.show()

    def target(self) -> QPoint | None:
        return self.mapToGlobal(self._dot) if self._dot is not None else None

    def _set_dot(self, point: QPoint | None) -> None:
        if point == self._dot:
            return
        for pos in (self._dot, point):
            if pos is not None:
                self.update(QRect(pos.x() - 13, pos.y() - 13, 27, 27))
        self._dot = point

    def enterEvent(self, event) -> None:
        if self.overlay:
            self._set_dot(event.position().toPoint())

    def mouseMoveEvent(self, event) -> None:
        if self.overlay:
            self._set_dot(event.position().toPoint())

    def leaveEvent(self, event) -> None:
        if self.overlay:
            self._set_dot(None)

    def mousePressEvent(self, event) -> None:
        if self.overlay and event.button() == Qt.RightButton:
            self.stop_requested.emit()

    def keyPressEvent(self, event) -> None:
        if self.overlay and event.key() == Qt.Key_Escape:
            self.stop_requested.emit()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        if self.overlay and self.isVisible():
            self.stop_requested.emit()
        super().closeEvent(event)

    def paintEvent(self, event) -> None:
        point = self._dot if self.overlay else self.rect().center()
        if point is None:
            return
        glow = QRadialGradient(point.x() + 0.5, point.y() + 0.5, 12.5)
        glow.setColorAt(0, QColor(255, 240, 218))
        glow.setColorAt(0.22, QColor(255, 20, 20))
        glow.setColorAt(0.42, QColor(255, 0, 0, 115))
        glow.setColorAt(1, QColor(255, 0, 0, 0))
        with QPainter(self) as painter:
            painter.fillRect(event.rect(), glow)
