from collections.abc import Mapping
from random import uniform

from kasumi.config import Animation
from kasumi.core.states import PetState


class AnimationController:
    """Select a sprite frame using elapsed milliseconds from a monotonic clock."""

    def __init__(self, settings: Animation, frame_counts: Mapping[PetState, int]):
        self._fps = {
            PetState.IDLE: settings.idle_fps,
            PetState.WALK: settings.walk_fps,
            PetState.SLEEP: settings.sleep_fps,
            PetState.GROOMING: settings.grooming_fps,
            PetState.DRAGGING: settings.dragging_fps,
        }
        self._counts = dict(frame_counts)
        for state in self._fps:
            if self._counts.get(state, 0) < 1:
                raise ValueError(f"No frames for {state.name}")
        self._settings = settings
        self._state = PetState.IDLE
        self.restart()

    def _open_duration(self) -> int:
        low = self._settings.blink_min_seconds
        high = self._settings.blink_max_seconds
        return max(1, round(1000 * uniform(low, high)))

    @property
    def blinking(self) -> bool:
        return self._state is PetState.IDLE and self._elapsed_ms >= self._blink_ms

    @property
    def animation(self) -> PetState:
        return self._state

    @property
    def frame_index(self) -> int:
        state = self.animation
        return (self._elapsed_ms * self._fps[state] // 1000) % self._counts[state]

    @property
    def next_frame_ms(self) -> int:
        fps = self._fps[self.animation]
        remaining = 1000 - (self._elapsed_ms * fps) % 1000
        delay = (remaining + fps - 1) // fps
        if self._state is PetState.IDLE:
            deadline = self._blink_ms
            if self.blinking:
                deadline += self._settings.blink_duration_ms
            delay = min(delay, deadline - self._elapsed_ms)
        return delay

    def set_state(self, state: PetState) -> None:
        if state is not self._state:
            self._state = state
            self.restart()

    def restart(self) -> None:
        self._elapsed_ms = 0
        if self._state is PetState.IDLE:
            self._blink_ms = self._open_duration()

    def advance(self, elapsed_ms: int) -> None:
        if elapsed_ms < 0:
            raise ValueError("Elapsed time must be non-negative")
        self._elapsed_ms += elapsed_ms
        if self._state is PetState.IDLE:
            duration = self._settings.blink_duration_ms
            while self._elapsed_ms >= self._blink_ms + duration:
                self._blink_ms += duration + self._open_duration()
