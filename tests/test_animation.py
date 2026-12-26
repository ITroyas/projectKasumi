import unittest

from kasumi.animation.controller import AnimationController
from kasumi.config import Animation
from kasumi.core.states import PetState


class AnimationTests(unittest.TestCase):
    def setUp(self):
        self.settings = Animation(idle_fps=2, walk_fps=8, sleep_fps=1)
        self.counts = {PetState.IDLE: 2, PetState.WALK: 4, PetState.SLEEP: 2}
        self.controller = AnimationController(self.settings, self.counts)

    def test_initial_frame(self):
        self.assertIs(self.controller.animation, PetState.IDLE)
        self.assertEqual(self.controller.frame_index, 0)

    def test_frame_boundaries_follow_configured_rates(self):
        for state, period in [
            (PetState.IDLE, 500),
            (PetState.WALK, 125),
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
            self.controller.advance(125)
            self.assertEqual(self.controller.frame_index, expected)

    def test_delayed_update_preserves_partial_frame(self):
        self.controller.set_state(PetState.WALK)
        self.controller.advance(1374)
        self.assertEqual(self.controller.frame_index, 2)
        self.controller.advance(1)
        self.assertEqual(self.controller.frame_index, 3)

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
        self.controller.advance(250)
        self.controller.restart()
        self.assertIs(self.controller.animation, PetState.WALK)
        self.assertEqual(self.controller.frame_index, 0)

    def test_drag_freezes_first_idle_frame_until_release(self):
        self.controller.set_state(PetState.WALK)
        self.controller.advance(125)
        self.controller.set_state(PetState.DRAGGING)
        self.controller.advance(500)
        self.assertIs(self.controller.animation, PetState.IDLE)
        self.assertEqual(self.controller.frame_index, 0)
        self.controller.set_state(PetState.IDLE)
        self.controller.advance(500)
        self.assertEqual(self.controller.frame_index, 1)

    def test_missing_or_empty_animation(self):
        for counts in ({}, self.counts | {PetState.SLEEP: 0}):
            with self.subTest(counts=counts):
                with self.assertRaises(ValueError):
                    AnimationController(self.settings, counts)

    def test_negative_elapsed_time(self):
        with self.assertRaises(ValueError):
            self.controller.advance(-1)
