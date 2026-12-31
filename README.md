# Project Kasumi v0.2.0

![Kasumi sitting beneath a flowering tree on a desktop with a sunset cityscape](docs/images/preview.png)

[![Release](https://img.shields.io/github/v/release/ITroyas/projectKasumi)](https://github.com/ITroyas/projectKasumi/releases/latest)
[![CI](https://github.com/ITroyas/projectKasumi/actions/workflows/ci.yaml/badge.svg)](https://github.com/ITroyas/projectKasumi/actions/workflows/ci.yaml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-444444)
![macOS Apple Silicon](https://img.shields.io/badge/macOS-Apple%20Silicon-222222)

I built Kasumi so a little version of my cat could keep me company while I work.
She wanders across the desktop, washes her paws, and occasionally curls up
for a nap. Drag her by the scruff to settle her on another monitor.

## What's new in v0.2.0

- **A new look for Kasumi.** Redesigned sprites give her a fresh look from
  the tips of her ears to her white paws. The new animations cover walking
  in eight directions, grooming, napping, and being picked up.
- **Laser play.** Choose **Играть (лазерка)** (Play) from the tray or menu bar and
  move the red dot across the desktop. Kasumi watches for a moment, then
  approaches or pounces. Try moving the dot as she jumps to dodge her paws.
- **Steps that follow her pace.** Walking frames advance with the distance
  Kasumi travels. You can tune her stride by direction in `config.toml`.
- **Uninterrupted naps.** Pick up a sleeping Kasumi and put her down
  somewhere else. She'll finish the rest of her nap there.

## Download

Both downloads include Python and PySide6.

| Platform | Latest release | Setup |
| --- | --- | --- |
| Linux x86_64 | [Kasumi-linux-x86_64.tar.gz](https://github.com/ITroyas/projectKasumi/releases/latest/download/Kasumi-linux-x86_64.tar.gz) | [Linux instructions](#linux) |
| macOS on Apple Silicon (M1 or newer) | [Kasumi-macos-arm64.zip](https://github.com/ITroyas/projectKasumi/releases/latest/download/Kasumi-macos-arm64.zip) | [Mac instructions](#macos) |

[All releases](https://github.com/ITroyas/projectKasumi/releases) · [Run from source](#development)

## Install and run

### macOS

1. Double-click `Kasumi-macos-arm64.zip` in Finder to extract it.
2. Drag `Kasumi.app` into **Applications** and open it.
3. Look for the cat icon in the menu bar near the clock. Use it to hide,
   show, play with, or quit Kasumi. The app runs without a Dock icon.

**First launch on macOS.** The current build lacks Apple Developer ID signing
and notarization. If macOS says it cannot verify the developer, confirm that
you downloaded the app from this project's release page. If you trust the
download, go to **System Settings → Privacy & Security**, find Kasumi under
**Security**, and choose **Open Anyway**.

### Linux

Use a graphical session with X11 or XWayland. The system needs EGL,
libxkbcommon, and Fontconfig.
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
- While sitting, she swishes her tail and blinks.
- She sometimes pauses to wash her paws.
- During laser play, she aims for the dot's position when she starts a
  pounce. Even if you hold it still, she sometimes misses.
- When you pick her up, she hangs below the pointer and turns as you drag.

## Controls

Open the cat icon in the Linux system tray or the macOS menu bar.
The menu labels are in Russian.

| Action | What happens |
| --- | --- |
| Left-click | Interrupt a pounce, stop a walk, wake Kasumi, or return her to the start of her idle animation. |
| Hold the left mouse button and drag | Move Kasumi to a new spot or another monitor. On release, she resumes her nap if she was asleep. Otherwise, she sits down. |
| Играть (лазерка) / Закончить игру | Start or stop laser play. Outside play mode Kasumi ignores pointer movement. |
| Скрыть Касуми | End play, hide Kasumi and pause updates. |
| Показать Касуми | Resume at the same position. |
| Выход | Quit the application. |

On Linux under Wayland or XWayland, play mode opens a transparent layer over
the available desktop area of Kasumi's monitor. It captures mouse input, so
clicks do not reach the windows underneath. Right-click the layer, press Esc
while it has focus, or choose **Закончить игру** in the tray to resume normal
desktop input. Native Wayland may still limit window positioning.

On Linux desktops without a system tray, keep the terminal open and press
`Ctrl+C` after the window appears. An interrupt during startup can be missed.

## Configuration

On Linux, edit `Kasumi/_internal/config.toml`. For a custom configuration
on macOS, edit [config.toml](config.toml) in the project root and
[run from source](#development) or rebuild the app. The Mac download
bundles the configuration inside `Kasumi.app`.
Restart Kasumi to apply changes. Back up your settings before replacing a build.

| Section | Current settings |
| --- | --- |
| `window` | 156 × 156 logical pixels. Set `always_on_top` to `false` to disable the topmost flag. |
| `movement` | 60 logical pixels/s, 33 ms between position updates, 0.65 s to reach full speed. |
| `animation` | 5 FPS sitting, 2 FPS sleeping, 7 FPS grooming, 6 FPS dragging and hunting. |
| `hunting` | During play, Kasumi pounces from 150–1000 logical pixels away (`min_distance` to `radius`). She walks toward more distant targets. After landing she waits 5 seconds (`cooldown_seconds`) before jumping again. |
| `behavior` | After 3–10 s of sitting, Kasumi has a 25% chance of grooming, a 20% chance of sleeping for 45–120 s, and a 55% chance of walking. |
| `assets` | `sprites_path` is relative to the configuration file. Keep the required `icon_path` setting. The tray currently uses the first idle frame. |

The laser is active immediately. Kasumi waits 1.5 seconds before approaching
or jumping at it. Set `hunting.start_delay_seconds` to a positive number
to adjust this pause. Ending play cancels it immediately.

Blinking is part of the idle animation. Set `hunting.probability` to 0 to disable pouncing.
Keep the sum of `sleep_probability` and `grooming_probability`
at or below 1.

Walking follows distance traveled. The stride settings use a reference width
of 128 logical pixels. South and sideways strides are 40 pixels, north and
diagonal strides are 42. At 156 px and 60 px/s this gives about 9.4–9.8 FPS.
All eight directions use frames 00–07. All strides scale with window width. While moving, Kasumi advances to the next pose
after at most 120 ms of scheduled frame time, even during braking.

### Replace the sprites

Under `assets/sprites/`, use transparent PNGs of the same dimensions, numbered
from `00.png` without gaps. The included frames are 156 × 156 and scale to
the configured window size.

| Directory | Frames | Purpose |
| --- | ---: | --- |
| `idle/` | 8 | Sitting, blinking and tail movement |
| `walk_directions/<direction>/` | 8 each | Walking in each direction |
| `sleep/` | 6 | Breathing during sleep |
| `grooming/` | 10 | Washing a paw |
| `dragging/` | 6 | Hanging from the pointer |
| `hunting/` | 12 | Right-facing pounce, mirrored for the left |

Hunting lasts one cycle. The jump spans the middle third of the frames.
All eight walking sequences must have equal lengths. Their folder names are `east`, `southeast`,
`south`, `southwest`, `west`, `northwest`, `north`, and `northeast`.
The `west/` folder is optional. If absent, Kasumi mirrors the `east/` frames
in memory at startup. If present, its PNGs take priority.

## Platform support

| Environment | Verification |
| --- | --- |
| macOS on Apple Silicon | ARM64 executable verified during the build. First launch confirmed on an Apple Silicon Mac. |
| Arch Linux with KDE Plasma and XWayland | Desktop movement, dragging, and tray controls tested. |
| Ubuntu 24.04 | Automated tests and an offscreen startup check of the packaged application. |
| Standalone X11 | Desktop testing pending. |
| Windows and Intel Macs | No prebuilt packages available. |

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

### Build a desktop package

Run PyInstaller on the target platform. For macOS, use an Apple Silicon
Mac with an ARM64 Python environment.

```sh
python -m pip install --no-index --find-links=./wheels "pyinstaller==6.22.3"
python -m PyInstaller Kasumi.spec
```

[Kasumi.spec](Kasumi.spec) bundles the assets and configuration for both platforms.

**Linux** — Run `./dist/Kasumi/Kasumi`. The build uses the host's
libxkbcommon and Fontconfig libraries for compatibility with Arch Linux.

**macOS** — Verify the architecture, launch the app, then package the
bundle with its directory structure and symbolic links intact.

```sh
lipo dist/Kasumi.app/Contents/MacOS/Kasumi -verify_arch arm64
open dist/Kasumi.app
ditto -c -k --sequesterRsrc --keepParent dist/Kasumi.app Kasumi-macos-arm64.zip
```

### Project structure

| Path | Responsibility |
| --- | --- |
| `kasumi/__main__.py` | Entry point for `python -m kasumi` |
| `kasumi/app.py` | Qt signals, timing, rendering, and shutdown |
| `kasumi/config.py` | TOML parsing and validation |
| `kasumi/core/` | State transitions, movement, and screen boundaries |
| `kasumi/animation/` | Sprite caching, frame selection, and animation timing |
| `kasumi/ui/` | Desktop window, laser pointer, mouse events, and tray menu |
| `tests/` | Automated behavior, animation, configuration, and UI tests |

## Roadmap

The next compatibility checks cover mixed-DPI displays, standalone X11,
and Windows.
