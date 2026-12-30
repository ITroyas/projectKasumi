import math
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config.toml"


class ConfigError(ValueError):
    """The configuration cannot be read or contains invalid settings."""


@dataclass(frozen=True)
class Window:
    width: int
    height: int
    always_on_top: bool


@dataclass(frozen=True)
class Animation:
    idle_fps: int
    stride_px: float
    sleep_fps: int
    side_stride_px: float = 0
    north_stride_px: float = 60
    diagonal_stride_px: float = 44
    dragging_fps: int = 8
    grooming_fps: int = 8
    hunting_fps: int = 7


@dataclass(frozen=True)
class Hunting:
    radius: float
    min_distance: float
    probability: float
    cooldown_seconds: float
    start_delay_seconds: float = 1.5


@dataclass(frozen=True)
class Movement:
    speed: float
    update_interval_ms: int
    acceleration_seconds: float = 0.65


@dataclass(frozen=True)
class Behavior:
    idle_min_seconds: int
    idle_max_seconds: int
    sleep_min_seconds: int
    sleep_max_seconds: int
    sleep_probability: float
    grooming_probability: float = 0.25
    grooming_min_cycles: int = 1
    grooming_max_cycles: int = 1


@dataclass(frozen=True)
class Assets:
    sprites_path: Path
    icon_path: Path


@dataclass(frozen=True)
class Config:
    window: Window
    animation: Animation
    hunting: Hunting
    movement: Movement
    behavior: Behavior
    assets: Assets


def _validate(key: str, value: object, expected: type, base: Path) -> object:
    if expected is Path:
        if not isinstance(value, str) or not value.strip() or "\x00" in value:
            raise ConfigError(f"{key}: expected a non-empty path")
        return base / value

    if expected is float and type(value) is int:
        value = float(value)
    if type(value) is not expected:
        raise ConfigError(f"{key}: expected {expected.__name__}")

    if key.endswith("_probability") or key == "hunting.probability":
        if not 0 <= value <= 1:
            raise ConfigError(f"{key}: expected a probability between 0 and 1")
    elif expected in (int, float) and (value <= 0 or not math.isfinite(value)):
        raise ConfigError(f"{key}: expected a positive finite number")
    return value


def load_config(path: Path = DEFAULT_CONFIG) -> Config:
    try:
        with path.open("rb") as stream:
            data = tomllib.load(stream)
    except (OSError, ValueError) as error:
        raise ConfigError(f"{path}: {error}") from error

    sections = {}
    for section in fields(Config):
        name = section.name
        table = data.get(name)
        if not isinstance(table, dict):
            raise ConfigError(f"Expected section [{name}]")
        values = {}
        for field in fields(section.type):
            key = f"{name}.{field.name}"
            if key == "hunting.start_delay_seconds" and field.name not in table:
                continue
            if (
                name == "animation"
                and field.name.endswith("_stride_px")
                and field.name not in table
            ):
                values[field.name] = values["stride_px"]
                continue
            if field.name not in table:
                raise ConfigError(f"Missing setting: {key}")
            values[field.name] = _validate(
                key, table[field.name], field.type, path.parent
            )
        sections[name] = section.type(**values)

    config = Config(**sections)
    if config.hunting.min_distance >= config.hunting.radius:
        raise ConfigError("hunting.min_distance must be smaller than hunting.radius")
    behavior = config.behavior
    if behavior.sleep_probability + behavior.grooming_probability > 1:
        raise ConfigError("Sum of sleep_probability and grooming_probability exceeds 1")
    if behavior.grooming_min_cycles > behavior.grooming_max_cycles:
        raise ConfigError("behavior.grooming_min_cycles exceeds grooming_max_cycles")
    if behavior.idle_min_seconds > behavior.idle_max_seconds:
        raise ConfigError("behavior.idle_min_seconds exceeds idle_max_seconds")
    if behavior.sleep_min_seconds > behavior.sleep_max_seconds:
        raise ConfigError("behavior.sleep_min_seconds exceeds sleep_max_seconds")
    return config
