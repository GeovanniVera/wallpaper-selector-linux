"""Adapter: scans the Steam Workshop directory (WallpaperRepositoryPort)."""

import json
import logging
from collections.abc import Callable
from pathlib import Path

from domain.entities import Wallpaper

logger = logging.getLogger(__name__)

_DEFAULT_LOG: Callable[[str], None] = logger.info

_PREVIEW_NAMES: tuple[str, ...] = ("preview.gif", "preview.jpg", "preview.png", "preview.jpeg")


class WallpaperRepository:
    """Discovers wallpapers under a Workshop directory."""

    def __init__(self, workshop_dir: Path, log: Callable[[str], None] | None = None) -> None:
        self._workshop_dir = workshop_dir
        self._log = log or _DEFAULT_LOG

    # ------------------------------------------------------------------
    # WallpaperRepositoryPort
    # ------------------------------------------------------------------

    def scan(self) -> dict[str, Wallpaper]:
        """Return ``{folder_str: Wallpaper}`` for every valid workshop item."""
        wallpapers: dict[str, Wallpaper] = {}
        if not self._workshop_dir.exists():
            self._log(f"No existe la carpeta: {self._workshop_dir}")
            return wallpapers

        for folder in sorted(self._workshop_dir.iterdir()):
            if not folder.is_dir():
                continue
            title, wtype = self._read_project_json(folder)
            preview = self.find_preview(folder)
            wallpapers[str(folder)] = Wallpaper(
                path=str(folder), title=title, type=wtype, preview=preview,
            )
        return wallpapers

    @staticmethod
    def find_preview(folder: Path) -> Path | None:
        """Return the first matching preview image path, or *None*."""
        for name in _PREVIEW_NAMES:
            p = folder / name
            if p.exists():
                return p
        return None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _read_project_json(self, folder: Path) -> tuple[str, str]:
        """Parse ``project.json`` inside *folder*, returning (title, type)."""
        project_file = folder / "project.json"
        title = folder.name
        wtype = "?"
        if project_file.exists():
            try:
                data = json.loads(project_file.read_text(encoding="utf-8", errors="ignore"))
                title = data.get("title", folder.name)
                wtype = data.get("type", "?")
            except (json.JSONDecodeError, OSError) as exc:
                self._log(f"Error leyendo {project_file}: {exc}")
        return title, wtype
