"""Domain entities — pure data, zero dependencies."""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Wallpaper:
    """Represents a single Wallpaper Engine workshop item."""

    path: str
    title: str
    type: str
    preview: Path | None = None
