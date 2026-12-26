import unittest
from contextlib import redirect_stderr
from io import StringIO
from unittest.mock import patch

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from kasumi.app import Kasumi
from kasumi.config import load_config
from kasumi.ui.tray import PetTray


class TrayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(
            ["kasumi", "-platform", "offscreen"]
        )

    def setUp(self):
        self.kasumi = Kasumi(load_config())
        self.addCleanup(
            self.app.setQuitOnLastWindowClosed, self.app.quitOnLastWindowClosed()
        )
        self.addCleanup(self.kasumi.shutdown)

    def start_with_tray(self):
        available = patch.object(PetTray, "isSystemTrayAvailable", return_value=True)
        with available, patch.object(PetTray, "show") as show:
            self.kasumi.setup_tray(self.app)
            show.assert_called_once()
        self.kasumi.start()
        self.assertFalse(self.app.quitOnLastWindowClosed())
        self.assertFalse(self.kasumi.tray.icon().pixmap(32, 32).isNull())
        toggle, separator, exit_action = self.kasumi.tray.contextMenu().actions()
        self.assertTrue(separator.isSeparator())
        return toggle, exit_action

    def test_toggle_pauses_and_resumes_at_same_position(self):
        toggle, _ = self.start_with_tray()
        position = self.kasumi.pet.position
        for _ in range(2):
            self.assertEqual(toggle.text(), "Скрыть Касуми")
            toggle.trigger()
            self.assertFalse(self.kasumi.window.isVisible())
            self.assertFalse(self.kasumi.timer.isActive())
            self.assertEqual(toggle.text(), "Показать Касуми")
            toggle.trigger()
            self.assertTrue(self.kasumi.window.isVisible())
            self.assertTrue(self.kasumi.timer.isActive())
            self.assertEqual(self.kasumi.pet.position, position)

    def test_exit_from_menu_stops_event_loop_and_timer(self):
        _, exit_action = self.start_with_tray()
        self.assertEqual(exit_action.text(), "Выход")
        self.app.aboutToQuit.connect(self.kasumi.shutdown)
        self.addCleanup(self.app.aboutToQuit.disconnect, self.kasumi.shutdown)
        timeout = QTimer()
        timeout.setSingleShot(True)
        timeout.timeout.connect(lambda: self.app.exit(1))
        timeout.start(1000)
        QTimer.singleShot(0, exit_action.trigger)
        with patch.object(PetTray, "hide") as hide:
            self.assertEqual(self.app.exec(), 0)
            hide.assert_called_once()
        timeout.stop()
        self.assertFalse(self.kasumi.window.isVisible())
        self.assertFalse(self.kasumi.timer.isActive())

    def test_unavailable_tray_keeps_window_accessible(self):
        errors = StringIO()
        with patch.object(PetTray, "isSystemTrayAvailable", return_value=False):
            with redirect_stderr(errors):
                self.kasumi.setup_tray(self.app)
        self.assertIsNone(self.kasumi.tray)
        self.assertIn("Ctrl+C", errors.getvalue())
        self.kasumi.start()
        self.kasumi.toggle_visibility()
        self.assertTrue(self.kasumi.window.isVisible())
        self.assertTrue(self.kasumi.timer.isActive())
