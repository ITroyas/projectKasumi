import math
import unittest
from random import Random

from kasumi.core.movement import Bounds, Screen, move_towards, nearest_bounds


class MovementTests(unittest.TestCase):
    def test_diagonal_step_uses_elapsed_time(self):
        target = (30, 40)
        first = move_towards((0, 0), target, 10, 0.25)
        self.assertAlmostEqual(first[0], 1.5)
        self.assertAlmostEqual(first[1], 2.0)
        second = move_towards(first, target, 10, 0.75)
        self.assertAlmostEqual(second[0], 6)
        self.assertAlmostEqual(second[1], 8)

    def test_stop_at_target_without_overshooting(self):
        target = (-3, -4)
        for seconds in (1, 10):
            self.assertEqual(move_towards((0, 0), target, 5, seconds), target)
        self.assertEqual(move_towards(target, target, 5, 0), target)

    def test_zero_elapsed_time(self):
        self.assertEqual(move_towards((1, 2), (3, 4), 60, 0), (1, 2))

    def test_invalid_speed_or_time(self):
        for speed, seconds in [
            (0, 1),
            (-1, 1),
            (math.inf, 1),
            (math.nan, 1),
            (1, -1),
            (1, math.inf),
            (1, math.nan),
        ]:
            with self.subTest(speed=speed, seconds=seconds):
                with self.assertRaises(ValueError):
                    move_towards((0, 0), (3, 4), speed, seconds)


class ScreenTests(unittest.TestCase):
    screens = (Screen(-1600, -200, 1500, 1000), Screen(0, 0, 1920, 1040))

    def test_negative_coordinates_and_window_size(self):
        area = nearest_bounds((-500, 0), self.screens, 128, 96)
        self.assertEqual(area, Bounds(-1600, -200, -228, 704))
        self.assertEqual(area.clamp((-1700, -300)), (-1600, -200))
        self.assertEqual(area.clamp((-100, 800)), (-228, 704))

    def test_gap_snaps_to_nearest_valid_position(self):
        for x, expected in [(-200, -228), (-30, 0)]:
            with self.subTest(x=x):
                area = nearest_bounds((x, 50), self.screens, 128, 128)
                self.assertEqual(area.clamp((x, 50)), (expected, 50))

    def test_random_walk_stays_on_current_screen(self):
        rng = Random(42)
        start = (-500, 0)
        area = nearest_bounds(start, self.screens, 128, 128)
        for _ in range(1000):
            target = area.random_target(rng)
            step = move_towards(start, target, 60, 0.033)
            for x, y in (target, step):
                self.assertTrue(-1600 <= x <= -228)
                self.assertTrue(-200 <= y <= 672)
            self.assertAlmostEqual(
                math.dist(start, step), min(1.98, math.dist(start, target))
            )

    def test_skip_small_screen_and_accept_exact_fit(self):
        screens = [Screen(0, 0, 127, 128), Screen(200, 10, 128, 128)]
        area = nearest_bounds((0, 0), screens, 128, 128)
        self.assertEqual(area.random_target(Random(42)), (200, 10))

    def test_no_suitable_screen(self):
        for screens in ([], [Screen(0, 0, 128, 127)]):
            with self.subTest(screens=screens):
                with self.assertRaises(ValueError):
                    nearest_bounds((0, 0), screens, 128, 128)

    def test_invalid_window_dimensions(self):
        for width, height in [(0, 128), (128, -1)]:
            with self.subTest(width=width, height=height):
                with self.assertRaises(ValueError):
                    nearest_bounds((0, 0), self.screens, width, height)
