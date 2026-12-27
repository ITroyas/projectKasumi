# Project Kasumi

![Kasumi sitting beneath a flowering tree on a desktop with a sunset cityscape](docs/images/preview.png)

[![Release](https://img.shields.io/github/v/release/ITroyas/projectKasumi)](https://github.com/ITroyas/projectKasumi/releases/latest)
[![CI](https://github.com/ITroyas/projectKasumi/actions/workflows/ci.yaml/badge.svg)](https://github.com/ITroyas/projectKasumi/actions/workflows/ci.yaml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-444444)

I built Kasumi to keep a little bit of my real cat's company while I work.
She wanders across the desktop, washes her paws, and occasionally curls up
for a nap. Drag her by the scruff to settle her on another monitor.

**[Download for Linux x86_64](https://github.com/ITroyas/projectKasumi/releases/latest/download/Kasumi-linux-x86_64.tar.gz)** · [All releases](https://github.com/ITroyas/projectKasumi/releases) · [Run from source](#development)

## Install and run

The Linux archive includes Python and PySide6. Use a graphical session with
X11 or XWayland. The system needs EGL, libxkbcommon, and Fontconfig.
On Ubuntu the corresponding packages are `libegl1`, `libxkbcommon0`, and
`libfontconfig1`.

Open a terminal in the folder containing the downloaded archive and run

```sh
tar -xzf Kasumi-linux-x86_64.tar.gz
./Kasumi/Kasumi
```

Keep the entire extracted `Kasumi/` folder together. The executable loads its
libraries, configuration, and sprites from the adjacent `_internal/` folder.

## Meet Kasumi

Kasumi appears near the center of the monitor under your pointer. Her
transparent, frameless window stays above other windows by default.

- She walks in eight directions, speeding up and slowing down as she goes.
  Her steps follow the distance she travels.
- While sitting, she swishes her tail and blinks independently.
- She sometimes washes her paws for two or three cycles, then sits again.
- When you pick her up, she hangs below the pointer and turns as you drag.

## Controls

| Action | What happens |
| --- | --- |
| Left-click | Stop a walk, wake Kasumi, or return her to the start of her idle animation. |
| Hold the left mouse button and drag | Pick her up. Release to let her sit. Drag her to another monitor to change where she walks. |
| Tray → Скрыть Касуми | Hide Kasumi and pause updates. |
| Tray → Показать Касуми | Resume at the same position. |
| Tray → Выход | Quit the application. |

If your desktop has no system tray, keep the terminal open and press
`Ctrl+C` after the window appears. An interrupt during startup can be missed.

## Configuration

For the Linux download, edit `Kasumi/_internal/config.toml`. When running
from source, edit [config.toml](config.toml) in the project root.
Restart Kasumi to apply changes. Back up your settings before replacing a build.

| Section | Current settings |
| --- | --- |
| `window` | 156 × 156 logical pixels. Set `always_on_top` to `false` to disable the topmost flag. |
| `movement` | 55 logical pixels/s, 33 ms between position updates, 0.65 s to reach full speed. |
| `animation` | 13 FPS walking at full speed, 3 FPS sitting, 2 FPS sleeping, 6 FPS grooming and dragging. |
| `behavior` | After 3–10 s of sitting, Kasumi has a 25% chance of grooming, a 20% chance of sleeping for 45–120 s, and a 55% chance of walking. |
| `assets` | `sprites_path` is relative to the configuration file. Keep the required `icon_path` setting. The tray currently uses the first idle frame. |

For a faster blink, lower `blink_duration_ms` from 90. The interval between
blinks is controlled separately by `blink_min_seconds` and `blink_max_seconds`
(2–5 seconds). Keep the sum of `sleep_probability` and `grooming_probability`
at or below 1.

### Replace the sprites

Under `assets/sprites/`, use transparent PNGs of the same dimensions, numbered
from `00.png` without gaps. The included frames are 128 × 128 and scale to
the configured window size.

| Directory | Frames | Purpose |
| --- | ---: | --- |
| `idle/` | 8 | Sitting and tail movement |
| `idle_blink/` | 8 | Closed-eye copies matching each idle pose |
| `walk_directions/<direction>/` | 8 each | Walking in each direction |
| `sleep/` | 3 | Breathing during sleep |
| `grooming/` | 12 | Washing a paw |
| `dragging/` | 6 | Hanging from the pointer |

Keep the idle and blink sequences equal in length. All eight walking sequences
must also have equal lengths. Their folder names are `east`, `southeast`,
`south`, `southwest`, `west`, `northwest`, `north`, and `northeast`.

## Platform support

The Linux x86_64 build was tested on Arch Linux with KDE Plasma and XWayland.
The Ubuntu 24.04 build workflow runs a startup check using Qt's offscreen
plugin. Standalone X11, Windows, and macOS desktop sessions remain unverified.

**If Kasumi animates in place**, the Wayland compositor may be controlling
window placement. Kasumi prefers XWayland when available and respects an
existing `QT_QPA_PLATFORM` setting. To select XWayland for one launch, run

```sh
QT_QPA_PLATFORM=xcb ./Kasumi/Kasumi
```

## Development

Use Python 3.11 or later. Run the following commands from the project root
in Bash or Zsh. The offline setup expects compatible wheels for the packages
and their dependencies in a local `wheels/` directory.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index --find-links=./wheels "PySide6>=6.5,<7" "pytest>=8" "ruff>=0.6"
python -B -m kasumi
```

### Checks

```sh
QT_QPA_PLATFORM=offscreen python -B -m pytest -q
python -B -m ruff check --no-cache kasumi tests
python -B -m ruff format --check --no-cache kasumi tests
```

Check window placement, dragging between displays, and tray behavior in a
graphical session as well.

### Build for Linux

```sh
python -m pip install --no-index --find-links=./wheels "pyinstaller==6.22.3"
python -m PyInstaller Kasumi.spec
./dist/Kasumi/Kasumi
```

[Kasumi.spec](Kasumi.spec) bundles the assets and configuration. It uses
the host's libxkbcommon and Fontconfig libraries for compatibility with Arch Linux.

### Project structure

| Path | Responsibility |
| --- | --- |
| `kasumi/__main__.py` | Entry point for `python -m kasumi` |
| `kasumi/app.py` | Qt signals, timing, rendering, and shutdown |
| `kasumi/config.py` | TOML parsing and validation |
| `kasumi/core/` | State transitions, movement, and screen boundaries |
| `kasumi/animation/` | Sprite caching, frame selection, and blink timing |
| `kasumi/ui/` | Desktop window, mouse events, and tray menu |
| `tests/` | Automated behavior, animation, configuration, and UI tests |

## Roadmap

The next compatibility checks cover mixed-DPI displays, standalone X11,
Windows, and macOS. Future interaction ideas include watching the pointer
and occasionally chasing it.
