import unittest
from dataclasses import replace
from unittest.mock import patch

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication

from kasumi.animation.sprites import SpriteCache
from kasumi.app import Kasumi
from kasumi.config import load_config
from kasumi.core.movement import Bounds
from kasumi.core.states import PetState
from kasumi.ui.pet_window import PetWindow


class PetWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(
            ["kasumi", "-platform", "offscreen"]
        )
        cls.config = load_config()
        cls.sprites = SpriteCache(cls.config.assets.sprites_path)

    def setUp(self):
        self.window = PetWindow(self.config.window)
        self.addCleanup(self.window.close)
        self.frame = self.sprites.frame(PetState.IDLE, 0, False)
        self.window.display((50, 50), self.frame)
        self.window.show()
        self.app.processEvents()
        self.center = self.window.rect().center()
        self.clicks = QSignalSpy(self.window.clicked)
        self.starts = QSignalSpy(self.window.drag_started)
        self.moves = QSignalSpy(self.window.dragged)
        self.ends = QSignalSpy(self.window.drag_finished)

    def test_transparent_frameless_window(self):
        flags = self.window.windowFlags()
        self.assertTrue(flags & Qt.FramelessWindowHint)
        self.assertTrue(flags & Qt.WindowStaysOnTopHint)
        self.assertTrue(self.window.testAttribute(Qt.WA_TranslucentBackground))
        self.assertEqual(self.window.width(), self.config.window.width)
        self.assertEqual(self.window.height(), self.config.window.height)

    def test_always_on_top_can_be_disabled(self):
        window = PetWindow(replace(self.config.window, always_on_top=False))
        self.addCleanup(window.close)
        self.assertFalse(window.windowFlags() & Qt.WindowStaysOnTopHint)

    def test_render_both_directions(self):
        for state, count in self.sprites.frame_counts.items():
            for index in range(count):
                for left in (False, True):
                    with self.subTest(state=state, index=index, left=left):
                        frame = self.sprites.frame(state, index, left)
                        self.window.display((50, 50), frame)
                        actual = self.window.grab()
                        expected = frame.scaled(
                            actual.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation
                        )
                        self.assertEqual(actual.toImage(), expected.toImage())

    def test_only_left_click_triggers_reaction(self):
        QTest.mouseClick(self.window, Qt.RightButton, pos=self.center)
        self.assertEqual(self.clicks.count(), 0)
        QTest.mouseClick(self.window, Qt.LeftButton, pos=self.center)
        self.assertEqual(self.clicks.count(), 1)
        self.assertEqual(self.starts.count(), 0)

    def test_small_motion_is_a_click(self):
        QTest.mousePress(self.window, Qt.LeftButton, pos=self.center)
        end = self.center + QPoint(1, 0)
        QTest.mouseMove(self.window, end)
        QTest.mouseRelease(self.window, Qt.LeftButton, pos=end)
        self.assertEqual(self.clicks.count(), 1)
        self.assertEqual(self.moves.count(), 0)
        self.assertEqual(self.starts.count(), 0)

    def test_drag_anchors_withers_without_click(self):
        cursor = self.window.pos() + self.center + QPoint(30, 20)
        anchor = QPoint(
            round(self.window.width() * 55 / 128),
            round(self.window.height() * 24 / 128),
        )
        QTest.mousePress(self.window, Qt.LeftButton, pos=self.center)
        QTest.mouseMove(self.window, self.center + QPoint(30, 20))
        self.assertEqual(self.starts.count(), 1)
        position, bounds, left = self.moves.at(0)
        self.assertFalse(left)
        self.assertEqual(QPoint(*position) + anchor, cursor)
        self.assertEqual(bounds, self.window.bounds_for(position))
        self.window.display(position, self.frame)
        QTest.mouseRelease(self.window, Qt.LeftButton, pos=anchor)
        self.assertEqual(self.moves.at(self.moves.count() - 1)[0], position)
        self.assertEqual(self.ends.count(), 1)
        self.assertEqual(self.clicks.count(), 0)

    def test_drag_left_facing_pet_and_release(self):
        kasumi = Kasumi(self.config)
        self.addCleanup(kasumi.shutdown)
        kasumi.start()
        window = kasumi.window
        cursor = window.pos() + self.center - QPoint(30, 0)
        QTest.mousePress(window, Qt.LeftButton, pos=self.center)
        QTest.mouseMove(window, self.center - QPoint(30, 0))
        self.assertIs(kasumi.pet.state, PetState.DRAGGING)
        anchor = QPoint(
            round(window.width() * 73 / 128), round(window.height() * 24 / 128)
        )
        self.assertEqual(window.pos() + anchor, cursor)
        self.assertTrue(kasumi.timer.isActive())
        self.assertEqual(kasumi.sprites.frame_counts[PetState.DRAGGING], 6)
        QTest.mouseRelease(window, Qt.LeftButton, pos=anchor)
        self.assertIs(kasumi.pet.state, PetState.IDLE)
        self.assertIs(kasumi.animation.animation, PetState.IDLE)
        self.assertEqual(kasumi.animation.frame_index, 0)

    def test_hide_ends_drag(self):
        QTest.mousePress(self.window, Qt.LeftButton, pos=self.center)
        QTest.mouseMove(self.window, self.center + QPoint(30, 0))
        self.window.hide()
        self.assertEqual(self.ends.count(), 1)
        self.assertEqual(self.clicks.count(), 0)

    def test_logical_screen_bounds(self):
        with patch.object(QApplication, "screens") as screens:
            screens.return_value = [MockScreen(-1600), MockScreen(0)]
            area = self.window.bounds_for((-500, 40))
            size = self.config.window
            self.assertEqual(area, Bounds(-1600, 0, -size.width, 900 - size.height))
            self.assertEqual(self.window.bounds_for((100, 40)).left, 0)

    def test_drag_turns_after_five_pixels_and_keeps_animation_phase(self):
        kasumi = Kasumi(self.config)
        self.addCleanup(kasumi.shutdown)
        kasumi.start()
        window = kasumi.window
        cursor = window.mapToGlobal(self.center)
        QTest.mousePress(window, Qt.LeftButton, pos=self.center)
        QTest.mouseMove(window, self.center + QPoint(30, 0))
        kasumi.animation.advance(340)
        for dx, dy, left in [
            (29, 0, False),
            (26, 0, False),
            (25, 0, True),
            (25, 30, True),
            (29, 30, True),
            (30, 30, False),
        ]:
            point = cursor + QPoint(dx, dy)
            QTest.mouseMove(window, window.mapFromGlobal(point))
            self.assertEqual(kasumi.pet.facing_left, left)
            self.assertEqual(kasumi.animation.frame_index, 2)
            expected = kasumi.sprites.frame(PetState.DRAGGING, 2, left)
            self.assertEqual(window.pixmap().toImage(), expected.toImage())
            anchor_x = round(window.width() * (73 if left else 55) / 128)
            self.assertEqual(window.x() + anchor_x, point.x())
        QTest.mouseRelease(window, Qt.LeftButton, pos=window.mapFromGlobal(point))
        self.assertIs(kasumi.pet.state, PetState.IDLE)


class MockScreen:
    def __init__(self, x):
        self.x = x

    def availableGeometry(self):
        return QRect(self.x, 0, 1600, 900)
