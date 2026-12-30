import unittest

from kasumi.animation.controller import AnimationController
from kasumi.config import Animation
from kasumi.core.movement import Direction
from kasumi.core.states import PetState


class AnimationTests(unittest.TestCase):
    def setUp(self):
        self.settings = Animation(idle_fps=2, stride_px=32, sleep_fps=1)
        self.counts = {PetState.IDLE: 2, PetState.WALK: 4, PetState.SLEEP: 2}
        self.counts[PetState.DRAGGING] = 6
        self.counts[PetState.HUNTING] = 12
        self.counts[PetState.GROOMING] = 10
        self.controller = AnimationController(self.settings, self.counts)

    def test_hunting_frames(self):
        self.controller.set_state(PetState.HUNTING)
        for i in range(12):
            self.assertEqual(self.controller.frame_index, i)
            self.controller.advance(self.controller.next_frame_ms)

    def test_initial_frame(self):
        self.assertIs(self.controller.animation, PetState.IDLE)
        self.assertEqual(self.controller.frame_index, 0)

    def test_frame_boundaries_follow_configured_rates(self):
        for state, period in [
            (PetState.IDLE, 500),
            (PetState.SLEEP, 1000),
        ]:
            with self.subTest(state=state):
                self.controller.set_state(state)
                self.assertIs(self.controller.animation, state)
                self.controller.advance(period - 1)
                self.assertEqual(self.controller.frame_index, 0)
                self.controller.advance(1)
                self.assertEqual(self.controller.frame_index, 1)

    def test_walk_loops_in_order(self):
        self.controller.set_state(PetState.WALK)
        for expected in (1, 2, 3, 0, 1):
            self.controller.advance_walk(8)
            self.assertEqual(self.controller.frame_index, expected)

    def test_delayed_update_preserves_partial_frame(self):
        self.controller.set_state(PetState.WALK)
        self.controller.advance_walk(23.5)
        self.assertEqual(self.controller.frame_index, 2)
        self.controller.advance_walk(0.5)
        self.assertEqual(self.controller.frame_index, 3)

    def test_walk_scales_with_width_and_preserves_phase(self):
        for width in (128, 156, 256):
            controller = AnimationController(self.settings, self.counts, width)
            controller.set_state(PetState.WALK)
            controller.advance_walk(width / 8)
            controller.advance(500)
            controller.advance_walk(0)
            controller.set_state(PetState.WALK)
            self.assertEqual(controller.frame_index, 2)
            controller.advance_walk(width / 8)
            self.assertEqual(controller.frame_index, 0)

    def test_slow_steps_have_a_deadline_only_while_moving(self):
        self.controller.set_state(PetState.WALK)
        self.controller.advance_walk(0, elapsed_ms=500)
        self.assertEqual(self.controller.walk_deadline_ms, 120)
        self.controller.advance_walk(0.1, elapsed_ms=119)
        self.assertEqual(self.controller.frame_index, 0)
        self.assertEqual(self.controller.walk_deadline_ms, 1)
        self.controller.advance_walk(0.01, elapsed_ms=1)
        self.assertEqual(self.controller.frame_index, 1)
        self.assertEqual(self.controller.walk_deadline_ms, 120)

    def test_turn_preserves_fractional_step(self):
        self.controller.set_state(PetState.WALK)
        self.controller.advance_walk(4, Direction.EAST)
        remaining = self.controller.distance_to_next_frame(Direction.SOUTHWEST)
        self.assertEqual(remaining, 5.5)
        self.controller.advance_walk(remaining, Direction.SOUTHWEST)
        self.assertEqual(self.controller.frame_index, 1)

    def test_same_state_preserves_progress(self):
        self.controller.advance(499)
        self.controller.set_state(PetState.IDLE)
        self.controller.advance(1)
        self.assertEqual(self.controller.frame_index, 1)

    def test_state_change_resets_elapsed_time(self):
        self.controller.advance(999)
        self.controller.set_state(PetState.WALK)
        self.assertEqual(self.controller.frame_index, 0)
        self.controller.advance(124)
        self.assertEqual(self.controller.frame_index, 0)

    def test_restart_replays_current_animation(self):
        self.controller.set_state(PetState.WALK)
        self.controller.advance_walk(16)
        self.controller.restart()
        self.assertIs(self.controller.animation, PetState.WALK)
        self.assertEqual(self.controller.frame_index, 0)

    def test_drag_loops_eight_frames_per_second(self):
        self.controller.set_state(PetState.WALK)
        self.controller.advance_walk(8)
        self.controller.set_state(PetState.DRAGGING)
        self.assertIs(self.controller.animation, PetState.DRAGGING)
        for index, delay in enumerate([125] * 12):
            self.assertEqual(self.controller.next_frame_ms, delay)
            self.controller.advance(delay - 1)
            self.assertEqual(self.controller.frame_index, index % 6)
            self.controller.advance(1)
        self.assertEqual(self.controller.frame_index, 0)
        self.controller.set_state(PetState.IDLE)
        self.controller.advance(500)
        self.assertEqual(self.controller.frame_index, 1)

    def test_grooming_loops_at_eight_fps(self):
        self.controller.set_state(PetState.GROOMING)
        for index in range(30):
            self.assertEqual(self.controller.frame_index, index % 10)
            self.controller.advance(125)
        self.assertEqual(self.controller.frame_index, 0)

    def test_missing_or_empty_animation(self):
        for counts in ({}, self.counts | {PetState.SLEEP: 0}):
            with self.subTest(counts=counts):
                with self.assertRaises(ValueError):
                    AnimationController(self.settings, counts)

    def test_negative_elapsed_time(self):
        with self.assertRaises(ValueError):
            self.controller.advance(-1)
