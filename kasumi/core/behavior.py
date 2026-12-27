import math
from random import Random

from kasumi.config import Config
from kasumi.core.movement import Bounds, Direction, Point, direction_to, move_towards
from kasumi.core.states import PetState


class BehaviorController:
    def __init__(
        self,
        config: Config,
        position: Point,
        bounds: Bounds,
        rng: Random | None = None,
        *,
        grooming_frames: int,
    ):
        self._settings = config.behavior
        self._movement = config.movement
        self._grooming_seconds = grooming_frames / config.animation.grooming_fps
        self._rng = rng if rng is not None else Random()
        self.bounds = bounds
        self.position = bounds.clamp(position)
        self.direction = Direction.EAST
        self.facing_left = False
        self._idle()

    def _idle(self) -> None:
        self.state = PetState.IDLE
        self.target: Point | None = None
        self.remaining = self._rng.uniform(
            self._settings.idle_min_seconds, self._settings.idle_max_seconds
        )

    def _choose_action(self) -> None:
        choice = self._rng.random()
        sleep = self._settings.sleep_probability
        if choice < sleep:
            self.state = PetState.SLEEP
            self.remaining = self._rng.uniform(
                self._settings.sleep_min_seconds, self._settings.sleep_max_seconds
            )
            return

        if choice < sleep + self._settings.grooming_probability:
            cycles = self._rng.randint(
                self._settings.grooming_min_cycles, self._settings.grooming_max_cycles
            )
            self.state = PetState.GROOMING
            self.remaining = cycles * self._grooming_seconds
            return

        target = self.bounds.random_target(self._rng)
        if target == self.position:
            self._idle()
            return
        self.direction = direction_to(self.position, target)
        if target[0] != self.position[0]:
            self.facing_left = target[0] < self.position[0]
        self.target = target
        self._walk_start = self.position
        self._walk_elapsed = 0.0
        self.state = PetState.WALK

    def update(self, elapsed_seconds: float) -> None:
        """Advance the current action by elapsed time from a monotonic clock."""
        if not math.isfinite(elapsed_seconds) or elapsed_seconds < 0:
            raise ValueError("Elapsed time must be non-negative and finite")
        if self.state is PetState.DRAGGING:
            return
        if self.state is PetState.WALK:
            assert self.target is not None
            self._walk_elapsed += elapsed_seconds
            self.position = move_towards(
                self._walk_start,
                self.target,
                self._movement.speed,
                self._walk_elapsed,
                acceleration_seconds=self._movement.acceleration_seconds,
            )
            if self.position == self.target:
                self._idle()
            return

        self.remaining = max(0.0, self.remaining - elapsed_seconds)
        if self.remaining < 1e-9:
            self.remaining = 0.0
            if self.state in (PetState.SLEEP, PetState.GROOMING):
                self._idle()
            else:
                self._choose_action()

    def click(self) -> None:
        if self.state is not PetState.DRAGGING:
            self._idle()

    def start_drag(self) -> None:
        self.state = PetState.DRAGGING
        self.target = None
        self.remaining = 0.0

    def drag_to(self, position: Point, bounds: Bounds) -> None:
        """Use the monitor selected for the requested window position."""
        if self.state is PetState.DRAGGING:
            self.bounds = bounds
            self.position = bounds.clamp(position)

    def end_drag(self) -> None:
        if self.state is PetState.DRAGGING:
            self._idle()
