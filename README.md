# Project Kasumi

Kasumi is a desktop pet inspired by a real cat. She walks in eight directions,
blinks while sitting, and curls up to sleep. Her transparent, frameless window
stays above other windows by default.

## Run locally

From the project root, start Kasumi in a graphical desktop session.
If you already have the project virtual environment, you can run it directly.

**Linux or macOS**

```sh
.venv/bin/python -B -m kasumi
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -B -m kasumi
```

For a new environment, follow [First-time setup](#first-time-setup).
With the environment active, the same command works on all three platforms.

```sh
python -B -m kasumi
```

## Controls

Kasumi starts near the center of the screen under the pointer. She picks
destinations within that screen's available area. Drag her to another
monitor to change where she walks.

| Action | Result |
| --- | --- |
| Left-click while walking or sleeping | Stop the walk or wake Kasumi. |
| Left-click while sitting | Restart the idle animation and waiting period. |
| Hold the left mouse button and drag | Move Kasumi. Release to let her sit. |
| Tray menu → Скрыть Касуми | Hide Kasumi and stop the update timer. |
| Tray menu → Показать Касуми | Resume at the same position. |
| Tray menu → Выход | Stop the timer, hide the tray icon, and quit. |

If the desktop has no system tray, keep the launching terminal open and
press `Ctrl+C` after the window appears. An interrupt sent during startup
can be missed. If that happens, press `Ctrl+C` again after startup.

## First-time setup

Use Python 3.11 or later with `venv` and pip. PySide6 provides the desktop
interface. pytest and Ruff are only needed for development. Version
constraints are in [pyproject.toml](pyproject.toml).

Create the environment once. For later sessions, use just the activation line.

**Linux or macOS (Bash or Zsh)**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Offline installation

Place compatible wheels for your Python version and platform, including
all transitive dependencies, in `wheels/` at the project root. The project
does not include these wheels. With the environment active, install PySide6.

```sh
python -m pip install --no-index --no-cache-dir --find-links=./wheels "PySide6>=6.5,<7"
```

For development, also install the test and lint tools.

```sh
python -m pip install --no-index --no-cache-dir --find-links=./wheels "pytest>=8" "ruff>=0.6"
```

## Configuration

Edit [config.toml](config.toml) and restart Kasumi. Window dimensions and
movement use Qt logical pixels, so screen scaling affects the physical size.

| Section | Current settings |
| --- | --- |
| `window` | `width` and `height` are 156. Set `always_on_top` to `false` to disable the topmost flag. |
| `movement` | `speed` is 55 pixels/s. Position updates run every 33 ms. Acceleration and braking each take up to 0.65 s. |
| `animation` | `walk_fps` is 13 at full speed. Steps slow down with movement. `sleep_fps` and `idle_fps` are 2. |
| `behavior` | After 3–10 s of sitting, Kasumi has a 20% chance of sleeping for 45–120 s. Otherwise she picks a walking target. |
| `assets` | `sprites_path` is relative to the configuration file. The tray uses the first idle frame. The loader requires `icon_path`, but the tray currently ignores it. |

To change blinking, adjust `blink_min_seconds` and `blink_max_seconds`
(currently 2–5 seconds between blinks). The two closed-eye frames share
`blink_duration_ms` (90 ms total). With four idle frames, `idle_fps`
controls how long the last frame stays visible after the eyes reopen.

## Replace the sprites

Use transparent PNGs with the same canvas size across all animations.
The current frames are 128 × 128 pixels and scale to fit the window.
Number each sequence from `00.png` without gaps. Restart after replacing files.

| Folder under `assets/sprites/` | Current frames | Playback |
| --- | --- | --- |
| `idle/` | 00–03 | Open eyes, two closed-eye frames, then open eyes. Other frame counts use regular playback. |
| `sleep/` | 00–02 | Loop at `sleep_fps`. Files ending in `.bak` are ignored. |
| `walk_directions/<direction>/` | 00–07 per direction | Each direction has its own artwork. All eight sequences must have the same frame count. |

The direction folders in clockwise order are `east`, `southeast`, `south`,
`southwest`, `west`, `northwest`, `north`, and `northeast`. The loader
uses these folders directly and ignores the earlier `walk/` folder.

## Architecture

| Path | Responsibility |
| --- | --- |
| `kasumi/__main__.py` | Entry point for `python -m kasumi`. |
| `kasumi/app.py` | Connect Qt signals, schedule updates, synchronize walking frames with distance traveled, and manage shutdown. |
| `kasumi/config.py` | Read TOML with `tomllib` and validate settings. |
| `kasumi/core/` | Choose states, destinations, and directions. Calculate movement and monitor bounds independently of Qt. |
| `kasumi/animation/` | Cache PNG frames and select frames for walking, blinking, and sleeping. |
| `kasumi/ui/` | Draw the pet, handle pointer events, and provide the tray menu. |
| `tests/` | Exercise configuration, movement, behavior, animations, window interactions, and tray actions. |

## Development checks

Run from the project root with the virtual environment active.
The tests use Qt's offscreen platform. Check actual window placement,
taskbar visibility, and tray behavior separately in a desktop session.

```sh
python -B -m pytest -q
python -B -m ruff check --no-cache kasumi tests
python -B -m ruff format --check --no-cache kasumi tests
```

## Platform notes

- **Linux with XWayland** was tested on a two-monitor desktop. When a Wayland
  session exposes `DISPLAY`, Kasumi prefers Qt's `xcb` plugin and lists
  `wayland` as a fallback. An explicit `QT_QPA_PLATFORM` takes precedence.
- **Native Wayland** kept the window centered on the tested desktop even
  when Qt reported changing coordinates. If XWayland is available, try
  `QT_QPA_PLATFORM=xcb .venv/bin/python -B -m kasumi`.
- **Linux with xcb** requests that the window manager hide the taskbar entry
  on each show. The tray icon remains available on supported desktops.
  A standalone X11 session has not been tested separately.
- **Windows and macOS** use Qt's default platform selection. Desktop behavior
  on these systems remains unverified.
