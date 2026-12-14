"""Application service — orchestrates the use cases through ports.

This layer is Qt-free. It owns the coordination state that used to live in
MainWindow (active wallpaper, crash status, selected screen) and calls the
ports' methods. The UI layer stays thin and merely maps signals to this API.
"""

import logging
from collections.abc import Callable
from typing import Any

from domain.entities import Wallpaper
from domain.ports import (
    AutostartPort,
    ConfigStorePort,
    ScreenDetectorPort,
    WallpaperEnginePort,
    WallpaperRepositoryPort,
)

logger = logging.getLogger(__name__)

_DEFAULT_LOG: Callable[[str], None] = logger.info

CONFIG_KEY_LAST_WALLPAPER = "last_wallpaper"
CONFIG_KEY_AUDIO_PROCESSING = "audio_processing"
CONFIG_KEY_SILENT = "silent"
CONFIG_KEY_SCREEN = "screen"

_FLAG_SILENT = "--silent"
_FLAG_NO_AUDIO_PROCESSING = "--no-audio-processing"


class WallpaperService:
    """Implements the application use cases by coordinating the ports."""

    def __init__(
        self,
        repository: WallpaperRepositoryPort,
        config_store: ConfigStorePort,
        engine: WallpaperEnginePort,
        autostart: AutostartPort,
        screen_detector: ScreenDetectorPort,
        default_screen: str,
        log: Callable[[str], None] | None = None,
    ) -> None:
        self._repository = repository
        self._config_store = config_store
        self._engine = engine
        self._autostart = autostart
        self._screen_detector = screen_detector
        self._default_screen = default_screen
        self._log = log or _DEFAULT_LOG

        self._active_wallpaper_path: str | None = None
        self._process_crashed: bool = False
        self._screen: str = default_screen

    # ------------------------------------------------------------------
    # State accessors (read by the UI layer)
    # ------------------------------------------------------------------

    @property
    def active_wallpaper_path(self) -> str | None:
        """Return the folder path of the running wallpaper, if any."""
        return self._active_wallpaper_path

    @property
    def process_crashed(self) -> bool:
        """Return *True* when the last engine process crashed."""
        return self._process_crashed

    @property
    def screen(self) -> str:
        """Return the currently selected monitor."""
        return self._screen

    # ------------------------------------------------------------------
    # Catalog & monitors
    # ------------------------------------------------------------------

    def scan(self) -> dict[str, Wallpaper]:
        """Rescan the workshop directory and return the wallpaper catalog."""
        return self._repository.scan()

    def detect_screens(self) -> list[str]:
        """Return the names of currently connected monitors."""
        return self._screen_detector.detect_screens()

    def select_initial_screen(self, saved: str | None, available: list[str]) -> str:
        """Pick the best monitor, store it and retarget the engine to it."""
        self._screen = self._screen_detector.select_screen(
            saved, available, self._default_screen,
        )
        self._engine.set_screen(self._screen)
        return self._screen

    def set_screen(self, screen: str) -> None:
        """Retarget the engine and autostart to *screen*."""
        self._screen = screen
        self._engine.set_screen(screen)
        self._autostart.set_screen(screen)

    # ------------------------------------------------------------------
    # Use cases
    # ------------------------------------------------------------------

    def apply(self, path: str, audio_flag: str | None = None) -> None:
        """Stop any running wallpaper and launch the one at *path*."""
        self.stop()
        self._engine.start(path, audio_flag)
        self._process_crashed = False
        self._active_wallpaper_path = path

    def stop(self) -> None:
        """Stop the engine and reset coordination state."""
        self._engine.stop()
        self._process_crashed = False
        self._active_wallpaper_path = None

    def restart_active(self, audio_flag: str | None = None) -> None:
        """Restart the running wallpaper on the current screen, if any."""
        if self._active_wallpaper_path is not None:
            self._process_crashed = False
            self._engine.start(self._active_wallpaper_path, audio_flag)

    @staticmethod
    def resolve_audio_flag(audio_processing: bool, silent: bool) -> str | None:
        """Translate audio preferences into the engine CLI flag."""
        if silent:
            return _FLAG_SILENT
        if not audio_processing:
            return _FLAG_NO_AUDIO_PROCESSING
        return None

    def set_autostart(self, path: str, audio_flag: str | None = None) -> bool:
        """Write the autostart .desktop file for *path* on the active screen."""
        self._autostart.set_screen(self._screen)
        return self._autostart.write(path, audio_flag)

    # ------------------------------------------------------------------
    # Engine events (wired by the UI layer)
    # ------------------------------------------------------------------

    def on_engine_crashed(self) -> None:
        """Mark the last engine run as crashed."""
        self._process_crashed = True

    def on_engine_finished_cleanly(self) -> None:
        """Clear the active wallpaper after a clean process exit."""
        self._active_wallpaper_path = None

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def load_config(self) -> dict[str, Any]:
        """Return the persisted config dict (empty when missing/corrupt)."""
        return self._config_store.load()

    def save_config(self, audio_processing: bool, silent: bool) -> bool:
        """Persist wallpaper, audio state and selected monitor to disk."""
        last = self._active_wallpaper_path
        if last is None:
            last = self._config_store.load().get(CONFIG_KEY_LAST_WALLPAPER, "")
        return self._config_store.save({
            CONFIG_KEY_LAST_WALLPAPER: last,
            CONFIG_KEY_AUDIO_PROCESSING: audio_processing,
            CONFIG_KEY_SILENT: silent,
            CONFIG_KEY_SCREEN: self._screen,
        })
