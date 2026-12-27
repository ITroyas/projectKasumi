import os
import signal
import sys
from math import ceil, dist

from PySide6.QtCore import QElapsedTimer, Qt, QTimer
from PySide6.QtGui import QCursor, QIcon
from PySide6.QtWidgets import QApplication

from kasumi.animation.controller import AnimationController
from kasumi.animation.sprites import SpriteCache
from kasumi.config import Config, load_config
from kasumi.core.behavior import BehaviorController
from kasumi.core.movement import Bounds, Point
from kasumi.core.states import PetState
from kasumi.ui.pet_window import PetWindow
from kasumi.ui.tray import PetTray


def configure_platform() -> None:
    env = os.environ
    wayland = env.get("WAYLAND_DISPLAY") or env.get("XDG_SESSION_TYPE") == "wayland"
    if sys.platform.startswith("linux") and wayland and env.get("DISPLAY"):
        env.setdefault("QT_QPA_PLATFORM", "xcb;wayland")


class Kasumi:
    def __init__(self, config: Config):
        self.config = config
        self.sprites = SpriteCache(config.assets.sprites_path)
        self.animation = AnimationController(
            config.animation, self.sprites.frame_counts
        )
        self.window = PetWindow(config.window)
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        self.window.setScreen(screen)
        origin = screen.availableGeometry().center() - self.window.rect().center()
        position = (origin.x(), origin.y())
        bounds = self.window.bounds_for(position)
        self.pet = BehaviorController(
            config,
            position,
            bounds,
            grooming_frames=self.sprites.frame_counts[PetState.GROOMING],
        )
        self._walk_fraction_ms = 0.0

        self.clock = QElapsedTimer()
        self.timer = QTimer(self.window)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.window.clicked.connect(self.click)
        self.window.drag_started.connect(self.start_drag)
        self.window.dragged.connect(self.drag)
        self.window.drag_finished.connect(self.release)
        self.tray: PetTray | None = None

    def setup_tray(self, app: QApplication) -> None:
        if not PetTray.isSystemTrayAvailable():
            print(
                "Kasumi: system tray unavailable. Press Ctrl+C to exit.",
                file=sys.stderr,
            )
            return

        icon = QIcon(self.sprites.frame(PetState.IDLE, 0, False))
        self.tray = PetTray(icon)
        self.tray.toggle_requested.connect(self.toggle_visibility)
        self.tray.quit_requested.connect(app.quit)
        app.setQuitOnLastWindowClosed(False)
        self.tray.show()

    def toggle_visibility(self) -> None:
        if self.tray is None:
            return
        if self.window.isVisible():
            self.window.hide()
            self.timer.stop()
        else:
            self.start()
        self.tray.set_pet_visible(self.window.isVisible())

    def shutdown(self) -> None:
        self.window.hide()
        self.timer.stop()
        if self.tray is not None:
            self.tray.hide()

    def start(self) -> None:
        self.clock.start()
        self.render()
        self.window.show()

    def render(self) -> None:
        state = self.pet.state
        self.animation.set_state(state)
        frame = self.sprites.frame(
            self.animation.animation,
            self.animation.frame_index,
            self.pet.facing_left,
            self.pet.direction,
            blinking=self.animation.blinking,
        )
        self.window.display(self.pet.position, frame)
        frame_ms = self.animation.next_frame_ms
        if state is PetState.WALK:
            interval = self.config.movement.update_interval_ms
        elif state is PetState.DRAGGING:
            interval = frame_ms
        else:
            interval = min(frame_ms, ceil(self.pet.remaining * 1000))
        self.timer.start(max(1, interval - self.clock.elapsed()))

    def tick(self) -> None:
        elapsed = self.clock.restart()
        previous = self.pet.position
        state = self.pet.state
        self.pet.update(elapsed / 1000)
        if self.pet.state is not state:
            self._walk_fraction_ms = 0.0
        elif state is PetState.WALK:
            # Convert actual travel to animation time at full walking speed.
            distance = dist(previous, self.pet.position)
            walk_ms = distance * 1000 / self.config.movement.speed
            walk_ms += self._walk_fraction_ms
            whole_ms = int(walk_ms)
            self._walk_fraction_ms = walk_ms - whole_ms
            self.animation.advance(whole_ms)
        else:
            self.animation.advance(elapsed)
        self.render()

    def click(self) -> None:
        self.pet.click()
        self.animation.restart()
        self.clock.restart()
        self.render()

    def start_drag(self) -> None:
        self.pet.start_drag()
        self.window.set_drag_anchor(self.pet.facing_left)
        self.clock.restart()

    def drag(self, position: Point, bounds: Bounds, facing_left: bool) -> None:
        self.pet.facing_left = facing_left
        self.pet.drag_to(position, bounds)
        if self.animation.animation is PetState.DRAGGING:
            frame = self.sprites.frame(
                PetState.DRAGGING, self.animation.frame_index, facing_left
            )
            self.window.display(self.pet.position, frame)
            return
        self.render()

    def release(self) -> None:
        self.pet.end_drag()
        self.clock.restart()
        self.render()


def main() -> int:
    configure_platform()
    app = QApplication(sys.argv)
    try:
        kasumi = Kasumi(load_config())
    except (ValueError, OSError) as error:
        print(f"Kasumi: {error}", file=sys.stderr)
        return 1

    kasumi.setup_tray(app)
    app.aboutToQuit.connect(kasumi.shutdown)
    previous = signal.signal(signal.SIGINT, lambda *_: app.quit())
    try:
        kasumi.start()
        return app.exec()
    finally:
        signal.signal(signal.SIGINT, previous)


if __name__ == "__main__":
    sys.exit(main())
