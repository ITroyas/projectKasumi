from PySide6.QtCore import Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon


class PetTray(QSystemTrayIcon):
    toggle_requested = Signal()
    quit_requested = Signal()

    def __init__(self, icon: QIcon):
        super().__init__(icon)
        self.setToolTip("Касуми")
        self._menu = QMenu()
        self._toggle = self._menu.addAction("Скрыть Касуми")
        self._toggle.triggered.connect(self.toggle_requested.emit)
        self._menu.addSeparator()
        self._quit = self._menu.addAction("Выход")
        self._quit.triggered.connect(self.quit_requested.emit)
        self.setContextMenu(self._menu)

    def set_pet_visible(self, visible: bool) -> None:
        self._toggle.setText("Скрыть Касуми" if visible else "Показать Касуми")
