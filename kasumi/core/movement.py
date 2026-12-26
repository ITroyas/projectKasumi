import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum, auto
from random import Random

Point = tuple[float, float]


class Direction(StrEnum):
    """Sprite folder names in clockwise order, with screen Y increasing down."""

    EAST = auto()
    SOUTHEAST = auto()
    SOUTH = auto()
    SOUTHWEST = auto()
    WEST = auto()
    NORTHWEST = auto()
    NORTH = auto()
    NORTHEAST = auto()


def direction_to(position: Point, target: Point) -> Direction:
    """Return the closest compass direction for a nonzero walk."""
    dx = target[0] - position[0]
    dy = target[1] - position[1]
    if dx == dy == 0:
        raise ValueError("A walk needs a distinct target")
    sector = math.floor(math.atan2(dy, dx) / (math.pi / 4) + 0.5)
    return tuple(Direction)[sector % 8]


@dataclass(frozen=True)
class Screen:
    """Available desktop area in Qt logical pixels."""

    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True)
class Bounds:
    """Inclusive limits for the pet window's top-left corner."""

    left: int
    top: int
    right: int
    bottom: int

    def clamp(self, position: Point) -> Point:
        x, y = position
        return (
            min(max(x, self.left), self.right),
            min(max(y, self.top), self.bottom),
        )

    def random_target(self, rng: Random) -> Point:
        return rng.randint(self.left, self.right), rng.randint(self.top, self.bottom)


def nearest_bounds(
    position: Point, screens: Sequence[Screen], width: int, height: int
) -> Bounds:
    """Choose the closest screen that fits the entire pet window."""
    if width <= 0 or height <= 0:
        raise ValueError("Window dimensions must be positive")

    areas = [
        Bounds(s.x, s.y, s.x + s.width - width, s.y + s.height - height)
        for s in screens
        if s.width >= width and s.height >= height
    ]
    if not areas:
        raise ValueError("No available screen fits the pet window")
    return min(areas, key=lambda area: math.dist(position, area.clamp(position)))


def move_towards(
    position: Point,
    target: Point,
    speed: float,
    elapsed_seconds: float,
    *,
    acceleration_seconds: float = 0.0,
) -> Point:
    """With acceleration, use the walk's original position and total elapsed time."""
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError("Speed must be positive and finite")
    if not math.isfinite(elapsed_seconds) or elapsed_seconds < 0:
        raise ValueError("Elapsed time must be non-negative and finite")
    if not math.isfinite(acceleration_seconds) or acceleration_seconds < 0:
        raise ValueError("Acceleration time must be non-negative and finite")

    distance = math.dist(position, target)
    if distance == 0:
        return target

    step = speed * elapsed_seconds
    if acceleration_seconds:
        acceleration = speed / acceleration_seconds
        # Short walks switch directly from acceleration to braking at halfway.
        ramp = min(acceleration_seconds, math.sqrt(distance / acceleration))
        cruise = max(0.0, distance / speed - acceleration_seconds)
        remaining = 2 * ramp + cruise - elapsed_seconds
        if remaining <= 0:
            return target
        if elapsed_seconds < ramp:
            step = 0.5 * acceleration * elapsed_seconds**2
        elif remaining <= ramp:
            step = distance - 0.5 * acceleration * remaining**2
        else:
            step = speed * (elapsed_seconds - ramp / 2)

    if step >= distance:
        return target

    x, y = position
    ratio = step / distance
    return x + (target[0] - x) * ratio, y + (target[1] - y) * ratio
