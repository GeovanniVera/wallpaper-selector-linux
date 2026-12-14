"""Adapter: detects connected monitors via system tools (ScreenDetectorPort).

Pure Python / no Qt — tries, in order: wlr-randr (Wayland), kscreen-doctor
(KDE Plasma), xrandr (X11).
"""

import logging
import re
import shutil
import subprocess
from collections.abc import Callable

logger = logging.getLogger(__name__)

_DEFAULT_LOG: Callable[[str], None] = logger.info

_SUBPROCESS_TIMEOUT = 10

# kscreen-doctor colorizes its output, so parsing must ignore SGR escapes.
_ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")

_TOOL_WLR_RANDR = "wlr-randr"
_TOOL_KSCREEN_DOCTOR = "kscreen-doctor"
_TOOL_XRANDR = "xrandr"

_TOOL_ARGS: dict[str, list[str]] = {
    _TOOL_WLR_RANDR: [],
    _TOOL_KSCREEN_DOCTOR: ["-o"],
    _TOOL_XRANDR: ["--query"],
}


class SystemScreenDetector:
    """Detects connected monitor names for ``--screen-root``."""

    def __init__(self, log: Callable[[str], None] | None = None) -> None:
        self._log = log or _DEFAULT_LOG

    # ------------------------------------------------------------------
    # ScreenDetectorPort
    # ------------------------------------------------------------------

    def detect_screens(self) -> list[str]:
        """Return the names of currently connected monitors (e.g. ``["DP-2"]``)."""
        screens: list[str] = []
        for name, parser in (
            (_TOOL_WLR_RANDR, _parse_wlr_randr),
            (_TOOL_KSCREEN_DOCTOR, _parse_kscreen_doctor),
            (_TOOL_XRANDR, _parse_xrandr),
        ):
            if shutil.which(name) is None:
                continue
            output = _run_output(name, self._log)
            if output is None:
                continue
            screens.extend(parser(output))

        seen: set[str] = set()
        unique = [s for s in screens if not (s in seen or seen.add(s))]
        if not unique:
            self._log(
                "No se detectaron monitores "
                "(wlr-randr/kscreen-doctor/xrandr no disponibles)."
            )
        return unique

    def select_screen(self, saved: str | None, available: list[str], default: str) -> str:
        """Pick the best monitor: saved config > default constant > first detected."""
        if saved and saved in available:
            return saved
        if default in available:
            if saved and saved != default:
                self._log(f"El monitor guardado ({saved}) no está conectado; usando {default}.")
            return default
        if available:
            return available[0]
        self._log(f"No hay monitores detectados; usando {saved or default}.")
        return saved or default


# ----------------------------------------------------------------------
# Parsers
# ----------------------------------------------------------------------

def _run_output(command: str, log: Callable[[str], None] = _DEFAULT_LOG) -> str | None:
    """Run a detection command with its flags and return stdout, or *None* on failure."""
    try:
        result = subprocess.run(
            [command, *_TOOL_ARGS.get(command, [])],
            capture_output=True,
            text=True,
            timeout=_SUBPROCESS_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"Error ejecutando {command}: {exc}")
        return None
    return result.stdout


def _strip_ansi(text: str) -> str:
    """Remove ANSI SGR escape sequences from tool output."""
    return _ANSI_ESCAPE_RE.sub("", text)


def _parse_wlr_randr(output: str) -> list[str]:
    """Parse ``wlr-randr``: non-indented lines are outputs, ``NAME: ...``."""
    screens: list[str] = []
    for line in _strip_ansi(output).splitlines():
        if not line or line[0].isspace():
            continue
        name, _, rest = line.partition(":")
        name = name.strip()
        if name and not rest.lstrip().startswith("disabled"):
            screens.append(name)
    return screens


def _parse_kscreen_doctor(output: str) -> list[str]:
    """Parse ``kscreen-doctor -o``: blocks starting with ``Output: <id> <name>``."""
    screens: list[str] = []
    current: str | None = None
    connected = False
    enabled = True
    for line in _strip_ansi(output).splitlines():
        stripped = line.strip()
        if stripped.startswith("Output:"):
            if current and connected and enabled:
                screens.append(current)
            parts = stripped.split()
            current = parts[2] if len(parts) >= 3 else None
            connected = False
            enabled = True
        elif stripped == "connected":
            connected = True
        elif stripped == "disabled":
            enabled = False
    if current and connected and enabled:
        screens.append(current)
    return screens


def _parse_xrandr(output: str) -> list[str]:
    """Parse ``xrandr --query``: lines like ``DP-2 connected primary ...``."""
    screens: list[str] = []
    for line in _strip_ansi(output).splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "connected":
            screens.append(parts[0])
    return screens
