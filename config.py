"""Application-wide constants. No business logic, no Qt imports."""

import os
import re
from pathlib import Path

_CONFIG_BASE = Path(
    os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
)

CONFIG_DIR = _CONFIG_BASE / "wallpaper-selector"
CONFIG_FILE = CONFIG_DIR / "config.json"
PATHS_ENV_FILE = CONFIG_DIR / "paths.env"
AUTOSTART_FILE = _CONFIG_BASE / "autostart" / "wallpaper-engine.desktop"

_DEFAULT_SCREEN = "DP-2"
_WALLPAPER_ENGINE_REL_PATH = Path("steamapps") / "common" / "wallpaper_engine"
_WORKSHOP_REL_PATH = Path("steamapps") / "workshop" / "content" / "431960"
_ASSETS_REL_PATH = _WALLPAPER_ENGINE_REL_PATH / "assets"

_ENV_WORKSHOP_DIR = "WALLPAPER_WORKSHOP_DIR"
_ENV_ASSETS_DIR = "WALLPAPER_ASSETS_DIR"
_ENV_SCREEN = "WALLPAPER_SCREEN"

_ACCEPTED_ENV_KEYS = (
    _ENV_WORKSHOP_DIR,
    _ENV_ASSETS_DIR,
    _ENV_SCREEN,
)

_VDF_PATH_RE = re.compile(r'"path"\s+"([^"]+)"')


def _strip_matching_quotes(value: str) -> str:
    """Remove a single matching pair of outer single or double quotes."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _load_paths_env(paths_file: Path = PATHS_ENV_FILE) -> None:
    """Load ``KEY=VALUE`` path overrides from ``paths.env`` into ``os.environ``.

    Only wallpaper path keys with non-empty values are accepted, blank lines
    and ``#`` comments are skipped, and an already-set non-empty environment
    variable always wins so a shell override is never clobbered. Unreadable or
    undecodable files are ignored.
    """
    try:
        lines = paths_file.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = _strip_matching_quotes(value.strip())
        if key not in _ACCEPTED_ENV_KEYS or not value:
            continue
        if not os.environ.get(key):
            os.environ[key] = value


def _steam_library_candidates() -> list[Path]:
    """Return the default Steam install roots and libraries from their VDFs."""
    home = Path.home()
    default_steam = home / ".local" / "share" / "Steam"
    data_home = os.environ.get("XDG_DATA_HOME")
    flatpak_steam = (
        home
        / ".var"
        / "app"
        / "com.valvesoftware.Steam"
        / ".local"
        / "share"
        / "Steam"
    )
    candidates: list[Path] = []
    if data_home:
        candidates.append(Path(data_home) / "Steam")
    candidates.extend([
        default_steam,
        home / ".steam" / "steam",
        flatpak_steam,
    ])

    libraries: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        for library in (candidate, *_libraries_from_vdf(candidate)):
            key = str(library)
            if key not in seen:
                seen.add(key)
                libraries.append(library)
    return libraries


def _libraries_from_vdf(steam_root: Path) -> list[Path]:
    """Extract extra library paths from ``<steam_root>/steamapps/libraryfolders.vdf``."""
    vdf = steam_root / "steamapps" / "libraryfolders.vdf"
    try:
        text = vdf.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return [Path(value) for value in _VDF_PATH_RE.findall(text)]


def _discover_steam_library() -> Path:
    """Pick the Steam library that holds Wallpaper Engine, or a neutral default."""
    libraries = _steam_library_candidates()
    for library in libraries:
        if (library / _WALLPAPER_ENGINE_REL_PATH).is_dir():
            return library
    for library in libraries:
        if (library / "steamapps").is_dir():
            return library
    return Path.home() / ".local" / "share" / "Steam"


_load_paths_env()

_STEAM_LIBRARY = _discover_steam_library()

WORKSHOP_DIR = Path(
    os.environ.get(_ENV_WORKSHOP_DIR)
    or (_STEAM_LIBRARY / _WORKSHOP_REL_PATH)
)
ASSETS_DIR = Path(
    os.environ.get(_ENV_ASSETS_DIR)
    or (_STEAM_LIBRARY / _ASSETS_REL_PATH)
)
SCREEN = os.environ.get(_ENV_SCREEN) or _DEFAULT_SCREEN

APP_ICON_NAME = "preferences-desktop-wallpaper"
STYLE_FILE = Path(__file__).parent / "style.qss"
