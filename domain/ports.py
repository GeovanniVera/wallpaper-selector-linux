"""Application ports (interfaces) — contracts the outer adapters must satisfy."""

from typing import Any, Protocol

from domain.entities import Wallpaper


class ConfigStorePort(Protocol):
    """Persists the application configuration dict."""

    def load(self) -> dict[str, Any]: ...

    def save(self, data: dict[str, Any]) -> bool: ...


class WallpaperRepositoryPort(Protocol):
    """Discovers wallpapers from the workshop directory."""

    def scan(self) -> dict[str, Wallpaper]: ...


class WallpaperEnginePort(Protocol):
    """Manages the linux-wallpaperengine process lifecycle."""

    def start(self, wallpaper_path: str, audio_flag: str | None = None) -> None: ...

    def stop(self) -> None: ...

    def is_running(self) -> bool: ...

    def set_screen(self, screen: str) -> None: ...


class AutostartPort(Protocol):
    """Writes the autostart .desktop file."""

    def set_screen(self, screen: str) -> None: ...

    def write(self, wallpaper_path: str, audio_flag: str | None = None) -> bool: ...


class ScreenDetectorPort(Protocol):
    """Detects connected monitors and picks the best one."""

    def detect_screens(self) -> list[str]: ...

    def select_screen(self, saved: str | None, available: list[str], default: str) -> str: ...
