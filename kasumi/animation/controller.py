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
    def _uses_blink(self) -> bool:
        return self._state is PetState.IDLE and self._counts[PetState.IDLE] == 4

    def _idle_frame(self) -> tuple[int, int]:
        """Return frame and deadline. Frames 1 and 2 have closed eyes."""
        elapsed = self._elapsed_ms
        if elapsed < self._reopen_ms:
            return 3, self._reopen_ms
        if elapsed < self._blink_ms:
            return 0, self._blink_ms
        duration = self._settings.blink_duration_ms
        midpoint = self._blink_ms + (duration + 1) // 2
        if elapsed < midpoint:
            return 1, midpoint
        return 2, self._blink_ms + duration

    @property
    def animation(self) -> PetState:
        if self._state is PetState.DRAGGING:
            return PetState.IDLE
        return self._state

    @property
    def frame_index(self) -> int:
        if self._uses_blink:
            return self._idle_frame()[0]
        state = self.animation
        return (self._elapsed_ms * self._fps[state] // 1000) % self._counts[state]

    @property
    def next_frame_ms(self) -> int | None:
        if self._state is PetState.DRAGGING:
            return None
        if self._uses_blink:
            return self._idle_frame()[1] - self._elapsed_ms
        fps = self._fps[self.animation]
        remaining = 1000 - (self._elapsed_ms * fps) % 1000
        return (remaining + fps - 1) // fps

    def set_state(self, state: PetState) -> None:
        if state is not self._state:
            self._state = state
            self.restart()

    def restart(self) -> None:
        self._elapsed_ms = 0
        if self._uses_blink:
            self._blink_ms = self._open_duration()
            self._reopen_ms = 0

    def advance(self, elapsed_ms: int) -> None:
        if elapsed_ms < 0:
            raise ValueError("Elapsed time must be non-negative")
        if self._state is not PetState.DRAGGING:
            self._elapsed_ms += elapsed_ms
        if self._uses_blink:
            duration = self._settings.blink_duration_ms
            while self._elapsed_ms >= self._blink_ms + duration:
                self._elapsed_ms -= self._blink_ms + duration
                self._blink_ms = self._open_duration()
                hold = max(1, round(1000 / self._settings.idle_fps))
                self._reopen_ms = min(hold, self._blink_ms)
