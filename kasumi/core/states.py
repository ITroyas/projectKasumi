from enum import Enum, auto


class PetState(Enum):
    IDLE = auto()
    WALK = auto()
    SLEEP = auto()
    GROOMING = auto()
    DRAGGING = auto()
