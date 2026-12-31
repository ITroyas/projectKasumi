import math
import unittest
from dataclasses import replace
from random import Random
from unittest.mock import Mock

from kasumi.config import Behavior, Movement, load_config
from kasumi.core.behavior import BehaviorController
from kasumi.core.movement import Bounds
from kasumi.core.states import PetState


class BehaviorTests(unittest.TestCase):
    def setUp(self):
        self.config = replace(
            load_config(),
            behavior=Behavior(3, 3, 10, 10, 0.25, 0.25, 2, 3),
            movement=Movement(speed=10, update_interval_ms=33, acceleration_seconds=1),
        )
        self.config = replace(
            self.config, hunting=replace(self.config.hunting, probability=0.25)
        )
        self.rng = Mock(wraps=Random(42))
        self.rng.random.return_value = 0.5
        self.rng.randint.side_effect = [20, 50]
        self.pet = BehaviorController(
            self.config,
            (50, 50),
            Bounds(0, 0, 100, 100),
            self.rng,
            grooming_frames=10,
            hunting_frames=12,
        )

    def test_idle_then_walk_until_arrival(self):
        self.pet.update(2)
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertEqual(self.pet.remaining, 1)
        self.pet.update(1)
        self.assertIs(self.pet.state, PetState.WALK)
        self.assertEqual(self.pet.target, (20, 50))
        self.assertTrue(self.pet.facing_left)
        self.pet.update(0.5)
        self.assertAlmostEqual(self.pet.position[0], 48.75)
        self.pet.update(3.5)
        self.assertEqual(self.pet.position, (20, 50))
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertIsNone(self.pet.target)
        self.assertEqual(self.pet.remaining, 3)

    def test_walk_accelerates_cruises_and_brakes(self):
        self.pet.update(3)
        # Half-second samples for a 30 px walk with one second at each ramp.
        for x in (48.75, 45, 40, 35, 30, 25, 21.25, 20):
            self.pet.update(0.5)
            self.assertAlmostEqual(self.pet.position[0], x)
            self.assertEqual(self.pet.position[1], 50)
        self.assertIs(self.pet.state, PetState.IDLE)

    def test_short_walk_brakes_at_midpoint(self):
        self.rng.randint.side_effect = [46, 50]
        self.pet.update(3)
        half_time = math.sqrt(4 / 10)
        for x in (49.5, 48, 46.5):
            self.pet.update(half_time / 2)
            self.assertAlmostEqual(self.pet.position[0], x)
            self.assertIs(self.pet.state, PetState.WALK)
        self.pet.update(half_time / 2)
        self.assertEqual(self.pet.position, (46, 50))
        self.assertIs(self.pet.state, PetState.IDLE)

    def test_grooming_finishes_after_selected_cycles(self):
        self.rng.random.return_value = 0.3
        self.rng.randint.side_effect = [2, 3]
        for cycles in (2, 3):
            self.pet.update(3)
            self.rng.randint.assert_called_with(2, 3)
            self.assertIs(self.pet.state, PetState.GROOMING)
            duration = cycles * (10 / self.config.animation.grooming_fps)
            self.assertAlmostEqual(self.pet.remaining, duration)
            self.pet.update(duration - 0.01)
            self.assertIs(self.pet.state, PetState.GROOMING)
            self.pet.update(0.01)
            self.assertIs(self.pet.state, PetState.IDLE)
            self.assertEqual(self.pet.position, (50, 50))

    def test_drag_interrupts_grooming(self):
        self.rng.random.return_value = 0.3
        self.rng.randint.side_effect = [3]
        self.pet.update(3)
        self.assertIs(self.pet.state, PetState.GROOMING)
        self.pet.start_drag()
        self.pet.update(10)
        self.assertIs(self.pet.state, PetState.DRAGGING)
        self.pet.end_drag()
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertEqual(self.pet.remaining, 3)

    def test_sleep_then_wake(self):
        self.rng.random.return_value = 0.1
        self.pet.update(3)
        self.assertIs(self.pet.state, PetState.SLEEP)
        self.pet.update(9)
        self.assertIs(self.pet.state, PetState.SLEEP)
        self.pet.update(1)
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertEqual(self.pet.position, (50, 50))

    def test_drag_pauses_sleep_and_resumes_at_new_position(self):
        self.rng.random.return_value = 0.1
        self.pet.update(3)
        self.pet.update(4)
        self.pet.start_drag()
        self.pet.drag_to((-200, 20), Bounds(-300, 0, -100, 100))
        self.pet.update(20)
        self.assertIs(self.pet.state, PetState.DRAGGING)
        self.pet.end_drag()
        self.assertIs(self.pet.state, PetState.SLEEP)
        self.assertEqual(self.pet.position, (-200, 20))
        self.assertEqual(self.pet.remaining, 6)
        self.pet.update(6)
        self.assertIs(self.pet.state, PetState.IDLE)

    def test_click_after_sleeping_drag_wakes_pet(self):
        self.rng.random.return_value = 0.1
        self.pet.update(3)
        self.pet.start_drag()
        self.pet.end_drag()
        self.pet.click()
        self.assertIs(self.pet.state, PetState.IDLE)
        self.pet.start_drag()
        self.pet.end_drag()
        self.assertIs(self.pet.state, PetState.IDLE)

    def test_click_resets_idle_timer(self):
        self.pet.update(2)
        self.pet.click()
        self.assertEqual(self.pet.remaining, 3)
        self.assertIs(self.pet.state, PetState.IDLE)

    def test_click_wakes_sleeping_pet(self):
        self.rng.random.return_value = 0.1
        self.pet.update(3)
        self.assertIs(self.pet.state, PetState.SLEEP)
        self.pet.click()
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertEqual(self.pet.remaining, 3)

    def test_click_stops_walk(self):
        self.pet.update(3)
        self.pet.update(1)
        stopped_at = self.pet.position
        self.assertEqual(stopped_at, (45, 50))
        self.pet.click()
        self.pet.update(1)
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertIsNone(self.pet.target)
        self.assertEqual(self.pet.position, stopped_at)

    def test_walk_after_click_starts_from_rest(self):
        self.rng.randint.side_effect = [20, 50, 80, 50]
        self.pet.update(3)
        self.pet.update(1)
        self.pet.click()
        self.pet.update(3)
        self.pet.update(0.5)
        self.assertFalse(self.pet.facing_left)
        self.assertAlmostEqual(self.pet.position[0], 46.25)

    def test_drag_cancels_walk_and_changes_monitor(self):
        self.pet.update(3)
        self.pet.start_drag()
        self.pet.drag_to((-500, 20), Bounds(-300, 0, -100, 100))
        self.pet.update(60)
        self.pet.click()
        self.assertIs(self.pet.state, PetState.DRAGGING)
        self.assertIsNone(self.pet.target)
        self.assertEqual(self.pet.position, (-300, 20))
        self.pet.end_drag()
        self.assertIs(self.pet.state, PetState.IDLE)
        self.rng.randint.side_effect = None
        self.pet.update(3)
        self.assertIs(self.pet.state, PetState.WALK)
        self.assertFalse(self.pet.facing_left)
        x, y = self.pet.target
        self.assertTrue(-300 <= x <= -100)
        self.assertTrue(0 <= y <= 100)

    def test_target_at_current_position_restarts_idle(self):
        self.rng.randint.side_effect = [50, 50]
        self.pet.update(3)
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertIsNone(self.pet.target)
        self.assertEqual(self.pet.remaining, 3)

    def test_no_automatic_hunting(self):
        self.rng.random.return_value = 0
        for i in range(20):
            self.pet.update(0.1, (310 + i, 128))
        self.assertIs(self.pet.state, PetState.IDLE)

    def test_restarting_play_resets_delay(self):
        self.rng.random.return_value = 0
        delay = self.config.hunting.start_delay_seconds
        for _ in range(2):
            self.pet.set_playing(True)
            self.pet.update(delay * 0.75, (320, 180))
            self.assertIs(self.pet.state, PetState.IDLE)
            self.pet.set_playing(False)
            self.assertFalse(self.pet.playing)
        self.pet.set_playing(True)
        self.pet.update(delay, (320, 180))
        self.assertIs(self.pet.state, PetState.HUNTING)

    def test_play_approach_pounce_and_stop(self):
        self.rng.random.return_value = 0
        self.pet.bounds = Bounds(0, 0, 2000, 900)
        self.pet.set_playing(True)
        delay = self.config.hunting.start_delay_seconds
        x, y = self.pet.position
        edge = x + self.config.window.width / 2 + self.config.hunting.radius
        center_y = y + self.config.window.height / 2
        outside = (edge + 1, center_y)
        self.pet.update(delay / 2, outside)
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertEqual(self.pet.position, (50, 50))
        self.pet.update(delay / 2 + 0.4, outside)
        self.assertIs(self.pet.state, PetState.WALK)
        self.assertGreater(self.pet.position[0], 50)
        self.pet.update(0.1, (edge, center_y))
        self.assertIs(self.pet.state, PetState.HUNTING)
        self.pet.set_playing(False)
        self.assertIs(self.pet.state, PetState.IDLE)
        self.assertIsNone(self.pet.target)

    def test_play_range_and_top_edge(self):
        self.rng.random.return_value = 0
        self.pet.position = (50, 0)
        self.pet.set_playing(True)
        self.pet.update(self.config.hunting.start_delay_seconds, (207, 78))
        self.assertIs(self.pet.state, PetState.IDLE)
        self.pet.update(0.1, (578, 78))
        self.assertIs(self.pet.state, PetState.HUNTING)
        self.pet.update(6 / self.config.animation.hunting_fps)
        self.assertEqual(self.pet.position[1], 0)

    def test_pounce_locks_target_and_recovers(self):
        self.rng.random.return_value = 0
        self.pet.set_playing(True)
        self.pet.update(self.config.hunting.start_delay_seconds, (320, 180))
        target = self.pet.target
        fps = self.config.animation.hunting_fps
        self.pet.update(4 / fps, (0, 0))
        self.assertEqual(self.pet.position, (50, 50))
        self.pet.update(2 / fps)
        self.assertTrue(50 < self.pet.position[0] < target[0])
        self.assertTrue(0 <= self.pet.position[1] < 50)
        self.pet.update(6 / fps)
        self.assertEqual(self.pet.position, target)
        self.pet.update(0.1, (320, 180))
        self.assertIs(self.pet.state, PetState.IDLE)
        self.pet.update(self.config.hunting.cooldown_seconds, (320, 180))
        self.assertIs(self.pet.state, PetState.HUNTING)

    def test_play_retries_and_drag_interrupts(self):
        self.pet.set_playing(True)
        self.rng.random.return_value = 0.9
        self.pet.update(self.config.hunting.start_delay_seconds, (-40, 128))
        self.assertIs(self.pet.state, PetState.IDLE)
        self.rng.random.return_value = 0
        self.pet.update(0.9, (-40, 128))
        self.assertTrue(self.pet.facing_left)
        self.assertIs(self.pet.state, PetState.HUNTING)
        self.pet.start_drag()
        self.assertIsNone(self.pet.target)
        self.pet.end_drag()
        self.assertIs(self.pet.state, PetState.IDLE)

    def test_invalid_elapsed_time(self):
        for seconds in (-1, math.inf, math.nan):
            with self.subTest(seconds=seconds):
                with self.assertRaises(ValueError):
                    self.pet.update(seconds)
