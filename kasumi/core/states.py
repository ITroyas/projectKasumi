from enum import Enum, auto


class PetState(Enum):
    IDLE = auto()
    WALK = auto()
    HUNTING = auto()
    SLEEP = auto()
    GROOMING = auto()
    DRAGGING = auto()
