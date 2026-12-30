from collections.abc import Mapping

from kasumi.config import Animation
from kasumi.core.movement import Direction
from kasumi.core.states import PetState


class AnimationController:
    """Select a sprite frame by walking distance or elapsed time."""

    def __init__(
        self,
        settings: Animation,
        frame_counts: Mapping[PetState, int],
        sprite_width: int = 128,
    ):
        self.stride_px = settings.stride_px * sprite_width / 128
        self._side_stride = (settings.side_stride_px or settings.stride_px) * (
            sprite_width / 128
        )
        self._north_stride = settings.north_stride_px * sprite_width / 128
        self._diagonal_stride = settings.diagonal_stride_px * sprite_width / 128
        self._fps = {
            PetState.IDLE: settings.idle_fps,
            PetState.HUNTING: settings.hunting_fps,
            PetState.SLEEP: settings.sleep_fps,
            PetState.GROOMING: settings.grooming_fps,
            PetState.DRAGGING: settings.dragging_fps,
        }
        self._counts = dict(frame_counts)
        for state in PetState:
            if self._counts.get(state, 0) < 1:
                raise ValueError(f"No frames for {state.name}")
        self._state = PetState.IDLE
        self.restart()

    @property
    def animation(self) -> PetState:
        return self._state

    @property
    def frame_index(self) -> int:
        state = self.animation
        if state is PetState.WALK:
            count = self._counts[state]
            return int(self._walk_phase * count + 1e-9) % count
        return (self._elapsed_ms * self._fps[state] // 1000) % self._counts[state]

    @property
    def next_frame_ms(self) -> int | None:
        if self.animation is PetState.WALK:
            return None
        fps = self._fps[self.animation]
        remaining = 1000 - (self._elapsed_ms * fps) % 1000
        return (remaining + fps - 1) // fps

    def set_state(self, state: PetState) -> None:
        if state is not self._state:
            self._state = state
            self.restart()

    def restart(self) -> None:
        self._elapsed_ms = 0
        self._walk_phase = 0.0
        self._frame_age_ms = 0

    @property
    def walk_deadline_ms(self) -> int:
        return 120 - self._frame_age_ms

    def stride_for(self, direction: Direction) -> float:
        if direction in (Direction.EAST, Direction.WEST):
            return self._side_stride
        if direction is Direction.NORTH:
            return self._north_stride
        if direction in (
            Direction.NORTHEAST,
            Direction.NORTHWEST,
            Direction.SOUTHEAST,
            Direction.SOUTHWEST,
        ):
            return self._diagonal_stride
        return self.stride_px

    def distance_to_next_frame(self, direction: Direction) -> float:
        count = self._counts[PetState.WALK]
        fraction = round(self._walk_phase * count, 10) % 1.0
        return (1.0 - fraction) * self.stride_for(direction) / count

    def advance_walk(
        self,
        distance: float,
        direction: Direction = Direction.EAST,
        elapsed_ms: int = 0,
    ) -> None:
        if distance < 0 or elapsed_ms < 0:
            raise ValueError("Walking distance and time must be non-negative")
        if not distance:
            return
        previous = self.frame_index
        self._walk_phase = (
            self._walk_phase + distance / self.stride_for(direction)
        ) % 1
        self._frame_age_ms += elapsed_ms
        if self.frame_index != previous:
            self._frame_age_ms = 0
        elif self.walk_deadline_ms <= 0:
            # Finish a slow step during acceleration or braking.
            self._walk_phase = ((previous + 1) / self._counts[PetState.WALK]) % 1
            self._frame_age_ms = 0

    def advance(self, elapsed_ms: int) -> None:
        if elapsed_ms < 0:
            raise ValueError("Elapsed time must be non-negative")
        self._elapsed_ms += elapsed_ms
