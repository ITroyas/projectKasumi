import math
import unittest
from unittest.mock import patch

from PySide6.QtGui import QPixmap, QTransform
from PySide6.QtWidgets import QApplication

from kasumi.app import Kasumi
from kasumi.config import load_config
from kasumi.core.movement import Bounds, direction_to
from kasumi.core.states import PetState

NAMES = "east southeast south southwest west northwest north northeast".split()


class DirectionTests(unittest.TestCase):
    def test_sector_edges(self):
        for i, name in enumerate(NAMES):
            for offset in (-22.49, 0, 22.49):
                with self.subTest(name=name, offset=offset):
                    angle = math.radians(i * 45 + offset)
                    target = (-10 + math.cos(angle), -20 + math.sin(angle))
                    self.assertEqual(direction_to((-10, -20), target), name)

    def test_stationary_position_has_no_direction(self):
        with self.assertRaises(ValueError):
            direction_to((1, 2), (1, 2))


class WalkSpriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(
            ["kasumi", "-platform", "offscreen"]
        )

    def test_render_each_direction(self):
        config = load_config()
        kasumi = Kasumi(config)
        self.addCleanup(kasumi.shutdown)
        kasumi.start()
        root = config.assets.sprites_path / "walk_directions"
        count = kasumi.sprites.frame_counts[PetState.WALK]
        self.assertEqual(count, 8)
        x, y = kasumi.pet.position
        for i, name in enumerate(NAMES):
            angle = math.radians(i * 45)
            target = (x + round(50 * math.cos(angle)), y + round(50 * math.sin(angle)))
            with patch.object(Bounds, "random_target", return_value=target):
                with patch.object(kasumi.pet._rng, "random", return_value=1.0):
                    kasumi.pet.update(kasumi.pet.remaining)
            self.assertEqual(kasumi.pet.direction, name)
            direction = kasumi.pet.direction
            stride = config.animation.stride_px
            if name in ("east", "west"):
                stride = config.animation.side_stride_px
            if name == "north":
                stride = config.animation.north_stride_px
            if i % 2:
                stride = config.animation.diagonal_stride_px
            step = stride * config.window.width / 128 / count
            kasumi.render()
            for index in range(count):
                with self.subTest(direction=name, index=index):
                    if index:
                        kasumi.animation.advance_walk(step, direction)
                    kasumi.render()
                    filename = f"{index:02}.png"
                    if name == "west" and not (root / name).exists():
                        east = QPixmap(str(root / "east" / filename))
                        expected = east.transformed(QTransform().scale(-1, 1))
                    else:
                        expected = QPixmap(str(root / name / filename))
                    actual = kasumi.window.pixmap()
                    self.assertEqual(actual.toImage(), expected.toImage())
            kasumi.animation.advance_walk(step, direction)
            self.assertEqual(kasumi.animation.frame_index, 0)
            kasumi.click()
