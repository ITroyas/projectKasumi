import unittest
from contextlib import redirect_stderr
from io import StringIO
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from kasumi.app import Kasumi
from kasumi.config import load_config
from kasumi.ui.laser import Laser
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
        toggle, play, separator, exit_action = self.kasumi.tray.contextMenu().actions()
        self.assertEqual(play.text(), "Играть (лазерка)")
        self.assertTrue(separator.isSeparator())
        return toggle, exit_action

    def test_overlay_tracks_outside_pet_and_exits(self):
        k = self.kasumi
        k.laser = Laser(overlay=True)
        k.laser.stop_requested.connect(k.toggle_play)
        self.start_with_tray()
        for escape in (True, False):
            k.toggle_play()
            self.app.processEvents()
            point = QPoint(40 if escape else 60, 50)
            QTest.mouseMove(k.laser, point)
            self.app.processEvents()
            target = k.laser.mapToGlobal(point)
            self.assertFalse(k.window.geometry().contains(target))
            self.assertEqual(k.laser.target(), target)
            with patch.object(k.pet, "update", wraps=k.pet.update) as update:
                k.tick()
                self.assertEqual(update.call_args.args[1], target.toTuple())
            if escape:
                QTest.keyClick(k.laser, Qt.Key_Escape)
            else:
                QTest.mouseClick(k.laser, Qt.RightButton, pos=point)
            self.assertFalse(k.pet.playing)
            self.assertFalse(k.laser.isVisible())

    def test_play_and_hide(self):
        toggle, _ = self.start_with_tray()
        play = self.kasumi.tray.contextMenu().actions()[1]
        for _ in range(2):
            play.trigger()
            self.assertTrue(self.kasumi.pet.playing)
            self.assertTrue(self.kasumi.laser.isVisible())
            self.assertEqual(play.text(), "Закончить игру")
            play.trigger()
            self.assertEqual(play.text(), "Играть (лазерка)")
            self.assertFalse(self.kasumi.laser.isVisible())
        play.trigger()
        toggle.trigger()
        self.assertFalse(self.kasumi.pet.playing)
        self.assertFalse(self.kasumi.laser.isVisible())
        self.assertFalse(play.isEnabled())
        toggle.trigger()
        self.assertTrue(play.isEnabled())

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
