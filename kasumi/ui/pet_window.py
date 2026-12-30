import sys

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QHideEvent, QMouseEvent, QPixmap, QShowEvent
from PySide6.QtWidgets import QApplication, QLabel

from kasumi.config import Window
from kasumi.core.movement import Bounds, Point, Screen, nearest_bounds


def _skip_taskbar(window_id: int) -> None:
    """Ask the X11 window manager to add only the skip-taskbar state."""
    import ctypes as c

    try:
        x11 = c.CDLL("libX11.so.6")
    except OSError:
        return

    class ClientMessage(c.Structure):
        _fields_ = [
            ("type", c.c_int),
            ("serial", c.c_ulong),
            ("send_event", c.c_int),
            ("display", c.c_void_p),
            ("window", c.c_ulong),
            ("message_type", c.c_ulong),
            ("format", c.c_int),
            ("data", c.c_long * 5),
        ]

    x11.XOpenDisplay.argtypes = [c.c_char_p]
    x11.XOpenDisplay.restype = c.c_void_p
    x11.XDefaultRootWindow.argtypes = [c.c_void_p]
    x11.XDefaultRootWindow.restype = c.c_ulong
    x11.XInternAtom.argtypes = [c.c_void_p, c.c_char_p, c.c_int]
    x11.XInternAtom.restype = c.c_ulong
    x11.XSendEvent.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_long, c.c_void_p]
    x11.XCloseDisplay.argtypes = [c.c_void_p]

    display = x11.XOpenDisplay(None)
    if not display:
        return
    try:
        root = x11.XDefaultRootWindow(display)
        event = (c.c_long * 24)()  # XEvent union storage
        message = ClientMessage.from_buffer(event)
        message.type = 33  # ClientMessage
        message.display = display
        message.window = window_id
        message.message_type = x11.XInternAtom(display, b"_NET_WM_STATE", 0)
        message.format = 32
        skip = x11.XInternAtom(display, b"_NET_WM_STATE_SKIP_TASKBAR", 0)
        message.data[:] = (1, skip, 0, 1, 0)  # Add state, source = application
        mask = (1 << 20) | (1 << 19)  # SubstructureRedirect | SubstructureNotify
        x11.XSendEvent(display, root, 0, mask, event)
    finally:
        x11.XCloseDisplay(display)


class PetWindow(QLabel):
    clicked = Signal()
    drag_started = Signal()
    dragged = Signal(object, object, bool)
    TURN_DISTANCE = 5
    drag_finished = Signal()

    def __init__(self, settings: Window):
        flags = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
        if settings.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        if sys.platform == "darwin":
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setFixedSize(settings.width, settings.height)
        self.setScaledContents(True)
        self._press: QPoint | None = None
        self.set_drag_anchor(False)
        self._dragging = False
        self._frame_key = None

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if sys.platform.startswith("linux") and QApplication.platformName() == "xcb":
            # Qt maps the native window after the non-spontaneous show event.
            if not event.spontaneous():
                QTimer.singleShot(0, self, self._apply_taskbar_hint)

    def _apply_taskbar_hint(self) -> None:
        if self.isVisible():
            QApplication.sync()
            _skip_taskbar(int(self.winId()))

    def bounds_for(self, position: Point) -> Bounds:
        screens = [
            Screen(*screen.availableGeometry().getRect())
            for screen in QApplication.screens()
        ]
        return nearest_bounds(position, screens, self.width(), self.height())

    def display(self, position: Point, frame: QPixmap) -> None:
        point = QPoint(round(position[0]), round(position[1]))
        if self.pos() != point:
            self.move(point)
        if self._frame_key != frame.cacheKey():
            self.setPixmap(frame)
            self._frame_key = frame.cacheKey()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            event.ignore()
            return
        self._press = event.globalPosition().toPoint()
        self._extreme_x = self._press.x()
        event.accept()

    def set_drag_anchor(self, facing_left: bool) -> None:
        self._facing_left = facing_left
        # Withers on the original 128 × 128 dragging frames.
        x = 73 if facing_left else 55
        self._offset = QPoint(
            round(self.width() * x / 128), round(self.height() * 24 / 128)
        )

    def _drag_to(self, cursor: QPoint) -> None:
        if self._press is None:
            return
        if not self._dragging:
            distance = (cursor - self._press).manhattanLength()
            if distance < QApplication.startDragDistance():
                return
            self._dragging = True
            self.drag_started.emit()
        # Measure reversals from the furthest point in the current direction.
        dx = cursor.x() - self._extreme_x
        reverse = dx if self._facing_left else -dx
        if reverse >= self.TURN_DISTANCE:
            self.set_drag_anchor(not self._facing_left)
            self._extreme_x = cursor.x()
        elif reverse < 0:
            self._extreme_x = cursor.x()
        point = cursor - self._offset
        position = (point.x(), point.y())
        bounds = self.bounds_for(position)
        self.dragged.emit(bounds.clamp(position), bounds, self._facing_left)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._drag_to(event.globalPosition().toPoint())

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self._press is None:
            event.ignore()
            return
        self._drag_to(event.globalPosition().toPoint())
        self._press = None
        if self._dragging:
            self._dragging = False
            self.drag_finished.emit()
        else:
            self.clicked.emit()
        event.accept()

    def hideEvent(self, event: QHideEvent) -> None:
        self._press = None
        if self._dragging:
            self._dragging = False
            self.drag_finished.emit()
        super().hideEvent(event)
