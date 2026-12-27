from pathlib import Path

from PySide6.QtGui import QPixmap, QTransform

from kasumi.core.movement import Direction
from kasumi.core.states import PetState


class SpriteError(ValueError):
    """A required animation is missing or contains invalid frames."""


def _frame_paths(directory: Path) -> list[Path]:
    paths = list(directory.glob("*.png"))
    if not paths:
        raise SpriteError(f"No PNG frames in {directory}")
    if any(not path.stem.isdecimal() for path in paths):
        raise SpriteError(f"Expected numbered PNG files in {directory}")
    paths.sort(key=lambda path: int(path.stem))
    for index, path in enumerate(paths):
        if int(path.stem) != index:
            raise SpriteError(f"Expected frame {index} in {directory}, got {path.name}")
    return paths


class SpriteCache:
    """Load once on the GUI thread after creating QApplication."""

    def __init__(self, root: Path):
        self._frames: dict[PetState, list[tuple[QPixmap, QPixmap]]] = {}
        mirror = QTransform().scale(-1, 1)
        self._size = None
        for state in (
            PetState.IDLE,
            PetState.SLEEP,
            PetState.DRAGGING,
            PetState.GROOMING,
        ):
            frames = self._load(root / state.name.lower())
            self._frames[state] = [(p, p.transformed(mirror)) for p in frames]

        blink = self._load(root / "idle_blink")
        if len(blink) != len(self._frames[PetState.IDLE]):
            raise SpriteError("idle_blink and idle must have matching frame counts")
        self._blink = [(p, p.transformed(mirror)) for p in blink]
        self._walk = {}
        for direction in Direction:
            directory = root / "walk_directions" / direction.value
            frames = self._load(directory)
            if self._walk and len(frames) != len(self._walk[Direction.EAST]):
                raise SpriteError(f"Inconsistent walk frame count: {directory}")
            self._walk[direction] = frames

    def _load(self, directory: Path) -> list[QPixmap]:
        frames = []
        for path in _frame_paths(directory):
            pixmap = QPixmap(str(path))
            if pixmap.isNull():
                raise SpriteError(f"Cannot load frame: {path}")
            if self._size is None:
                self._size = pixmap.size()
            elif pixmap.size() != self._size:
                raise SpriteError(f"Inconsistent frame size: {path}")
            frames.append(pixmap)
        return frames

    @property
    def frame_counts(self) -> dict[PetState, int]:
        counts = {state: len(frames) for state, frames in self._frames.items()}
        counts[PetState.WALK] = len(self._walk[Direction.EAST])
        return counts

    def frame(
        self,
        animation: PetState,
        index: int,
        facing_left: bool,
        direction: Direction | None = None,
        *,
        blinking: bool = False,
    ) -> QPixmap:
        if animation is PetState.WALK:
            if direction is None:
                direction = Direction.WEST if facing_left else Direction.EAST
            return self._walk[direction][index]
        frames = self._frames[animation]
        if blinking and animation is PetState.IDLE:
            frames = self._blink
        right, left = frames[index]
        return left if facing_left else right
