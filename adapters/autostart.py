"""Adapter: writes the XDG autostart .desktop file (AutostartPort)."""

import logging
from collections.abc import Callable
from pathlib import Path

logger = logging.getLogger(__name__)

_DEFAULT_LOG: Callable[[str], None] = logger.info


class AutostartManager:
    """Writes a ``.desktop`` file so the wallpaper starts on login."""

    def __init__(
        self,
        autostart_file: Path,
        assets_dir: Path,
        screen: str,
        log: Callable[[str], None] | None = None,
    ) -> None:
        self._autostart_file = autostart_file
        self._assets_dir = assets_dir
        self._screen = screen
        self._log = log or _DEFAULT_LOG

    # ------------------------------------------------------------------
    # AutostartPort
    # ------------------------------------------------------------------

    def set_screen(self, screen: str) -> None:
        """Retarget the monitor used for the autostart .desktop file."""
        self._screen = screen

    def write(self, wallpaper_path: str, audio_flag: str | None = None) -> bool:
        """Create or overwrite the autostart ``.desktop`` file. Return success."""
        audio_part = f"{audio_flag} " if audio_flag else ""
        exec_cmd = (
            f'linux-wallpaperengine --assets-dir "{self._assets_dir}" '
            f'--screen-root {self._screen} --scaling fill {audio_part}"{wallpaper_path}/"'
        )
        content = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Wallpaper Engine Autostart\n"
            f"Exec={exec_cmd}\n"
            "X-GNOME-Autostart-enabled=true\n"
        )

        try:
            self._autostart_file.parent.mkdir(parents=True, exist_ok=True)
            self._autostart_file.write_text(content)
            self._log(f"Autostart configurado: {self._autostart_file}")
            return True
        except OSError as exc:
            self._log(f"Error al configurar autostart: {exc}")
            return False
