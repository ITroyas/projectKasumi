import tomllib
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from kasumi.config import DEFAULT_CONFIG, ConfigError, load_config


class ConfigTests(unittest.TestCase):
    def test_project_config(self):
        config = load_config()
        with DEFAULT_CONFIG.open("rb") as stream:
            data = tomllib.load(stream)
        self.assertEqual(config.window.width, data["window"]["width"])
        self.assertEqual(config.animation.stride_px, data["animation"]["stride_px"])
        self.assertEqual(config.movement.speed, data["movement"]["speed"])
        self.assertEqual(
            config.behavior.sleep_probability, data["behavior"]["sleep_probability"]
        )

    def test_relative_assets_use_config_directory(self):
        path = Path("settings/custom.toml")
        data = tomllib.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
        data["assets"] = {"sprites_path": "frames", "icon_path": "cat.png"}
        with (
            patch.object(Path, "open", return_value=BytesIO()),
            patch.object(tomllib, "load", return_value=data),
        ):
            assets = load_config(path).assets
        self.assertEqual(assets.sprites_path, path.parent / "frames")
        self.assertEqual(assets.icon_path, path.parent / "cat.png")

    def test_missing_file(self):
        with patch.object(Path, "open", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(ConfigError, "missing.toml"):
                load_config(Path("missing.toml"))

    def test_invalid_toml(self):
        with patch.object(Path, "open", return_value=BytesIO(b"[window")):
            with self.assertRaises(ConfigError) as error:
                load_config()
        self.assertIsInstance(error.exception.__cause__, tomllib.TOMLDecodeError)

    def test_invalid_settings(self):
        source = DEFAULT_CONFIG.read_text(encoding="utf-8")
        cases = [
            ("window", "width", True),
            ("window", "always_on_top", 1),
            ("animation", "stride_px", 0),
            ("animation", "diagonal_stride_px", -1),
            ("hunting", "start_delay_seconds", -1),
            ("movement", "speed", float("inf")),
            ("movement", "update_interval_ms", -1),
            ("behavior", "sleep_probability", float("nan")),
            ("behavior", "sleep_probability", 1.1),
            ("behavior", "sleep_probability", -0.1),
            ("assets", "icon_path", " "),
        ]
        for section, key, value in cases:
            with self.subTest(section=section, key=key, value=value):
                data = tomllib.loads(source)
                data[section][key] = value
                self.assert_invalid(data, f"{section}.{key}")

    def test_grooming_limits(self):
        data = tomllib.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
        data["animation"]["grooming_fps"] = 0
        self.assert_invalid(data, "animation.grooming_fps")
        data["animation"]["grooming_fps"] = 6
        data["behavior"].update(sleep_probability=0.6, grooming_probability=0.5)
        self.assert_invalid(data, "grooming_probability")
        data["behavior"].update(grooming_probability=0.2, grooming_min_cycles=4)
        data["behavior"]["grooming_max_cycles"] = 3
        self.assert_invalid(data, "grooming_min_cycles")

    def test_missing_section_and_key(self):
        data = tomllib.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
        del data["animation"]["idle_fps"]
        self.assert_invalid(data, "animation.idle_fps")
        del data["animation"]
        self.assert_invalid(data, "[animation]")

    def test_reversed_intervals(self):
        for state in ("idle", "sleep"):
            with self.subTest(state=state):
                data = tomllib.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
                data["behavior"][f"{state}_min_seconds"] = 10
                data["behavior"][f"{state}_max_seconds"] = 5
                self.assert_invalid(data, f"behavior.{state}_min_seconds")

    def assert_invalid(self, data, expected):
        with patch.object(tomllib, "load", return_value=data):
            with self.assertRaises(ConfigError) as error:
                load_config()
        self.assertIn(expected, str(error.exception))
