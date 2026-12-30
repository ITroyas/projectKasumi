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
        hunting_frames: int,
    ):
        self._settings = config.behavior
        self._hunt = config.hunting
        self._hunt_seconds = hunting_frames / config.animation.hunting_fps
        self._window = config.window
        self.playing = False
        self._resume_sleep = False
        self._start_delay = 0.0
        self._cooldown = 0.0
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

    def set_playing(self, enabled: bool) -> None:
        self.playing = enabled
        self._start_delay = self._hunt.start_delay_seconds if enabled else 0.0
        self._cooldown = 0.0
        self._idle()

    def _play(self, cursor: Point | None, elapsed: float) -> None:
        if self._start_delay:
            elapsed -= self._start_delay
            self._start_delay = max(0.0, -elapsed)
            if elapsed < 0:
                return
        if cursor is None:
            return
        w, h = self._window.width, self._window.height
        center = (self.position[0] + w / 2, self.position[1] + h / 2)
        distance = math.dist(center, cursor)
        self.facing_left = cursor[0] < center[0]
        if distance > self._hunt.radius:
            goal = self.bounds.clamp((cursor[0] - w / 2, cursor[1] - h / 2))
            if goal != self.position:
                self.direction = direction_to(self.position, goal)
                self.state = PetState.WALK
                self.target = goal
                self.position = move_towards(
                    self.position, goal, self._movement.speed, elapsed
                )
                return
        if self.state is PetState.WALK:
            self._idle()
        if (
            self._cooldown
            or not self._hunt.min_distance <= distance <= self._hunt.radius
        ):
            return
        if self._rng.random() >= self._hunt.probability:
            self._cooldown = 0.8
            return
        # Align the landing paw with the sampled cursor position.
        paw_x = 22 if self.facing_left else 134
        self.target = self.bounds.clamp(
            (cursor[0] - w * paw_x / 156, cursor[1] - h * 146 / 156)
        )
        if self._rng.random() < 0.2:
            offset = w * 0.12 * (-1 if self.facing_left else 1)
            self.target = self.bounds.clamp((self.target[0] + offset, self.target[1]))
        self._launch = self.position
        self.state = PetState.HUNTING
        self.remaining = self._hunt_seconds
        self._cooldown = self.remaining + self._hunt.cooldown_seconds

    def _pounce(self) -> None:
        assert self.target is not None
        # The middle third spans takeoff (04) to landing (08) in the 12-frame set.
        phase = 1 - self.remaining / self._hunt_seconds
        t = min(1.0, max(0.0, phase * 3 - 1))
        progress = t * t * (3 - 2 * t)
        x, y = self._launch
        height = min(
            math.dist(self._launch, self.target) * 0.22,
            self._window.height / 2,
            min(y, self.target[1]) - self.bounds.top,
        )
        lift = 4 * height * progress * (1 - progress)
        self.position = (
            x + (self.target[0] - x) * progress,
            y + (self.target[1] - y) * progress - lift,
        )

    def update(self, elapsed_seconds: float, cursor: Point | None = None) -> None:
        """Advance the current action by elapsed time from a monotonic clock."""
        if not math.isfinite(elapsed_seconds) or elapsed_seconds < 0:
            raise ValueError("Elapsed time must be non-negative and finite")
        self._cooldown = max(0.0, self._cooldown - elapsed_seconds)
        if self.state is PetState.DRAGGING:
            return
        if self.playing and self.state in (PetState.IDLE, PetState.WALK):
            self._play(cursor, elapsed_seconds)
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
        if self.state is PetState.HUNTING:
            self._pounce()
        if self.remaining < 1e-9:
            self.remaining = 0.0
            if self.state in (PetState.SLEEP, PetState.GROOMING, PetState.HUNTING):
                self._idle()
            else:
                self._choose_action()

    def click(self) -> None:
        if self.state is not PetState.DRAGGING:
            self._idle()

    def start_drag(self) -> None:
        if self.state is PetState.DRAGGING:
            return
        self._resume_sleep = self.state is PetState.SLEEP
        if not self._resume_sleep:
            self.remaining = 0.0
        self.state = PetState.DRAGGING
        self.target = None

    def drag_to(self, position: Point, bounds: Bounds) -> None:
        """Use the monitor selected for the requested window position."""
        if self.state is PetState.DRAGGING:
            self.bounds = bounds
            self.position = bounds.clamp(position)

    def end_drag(self) -> None:
        if self.state is not PetState.DRAGGING:
            return
        if self._resume_sleep:
            self._resume_sleep = False
            self.state = PetState.SLEEP
        else:
            self._idle()
