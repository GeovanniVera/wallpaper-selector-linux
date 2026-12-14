"""Adapter: QProcess wrapper around linux-wallpaperengine (WallpaperEnginePort).

This adapter intentionally depends on PyQt6.QtCore (QObject, QProcess, Signal)
to provide a signal-based interface. It must NOT import Qt widget classes,
so it stays usable in tests without a QApplication for its non-Qt parts.
"""

import logging
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, pyqtSignal

logger = logging.getLogger(__name__)

_DEFAULT_LOG: Callable[[str], None] = logger.info
_STOP_TIMEOUT_MS = 2000


class QtWallpaperEngine(QObject):
    """Manages the lifecycle of a single ``linux-wallpaperengine`` process."""

    output_received = pyqtSignal(str)
    crashed = pyqtSignal()
    finished_cleanly = pyqtSignal()

    def __init__(
        self,
        assets_dir: Path,
        screen: str,
        parent: QObject | None = None,
        log: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._assets_dir = assets_dir
        self._screen = screen
        self._log = log or _DEFAULT_LOG
        self._process: QProcess | None = None

    # ------------------------------------------------------------------
    # WallpaperEnginePort
    # ------------------------------------------------------------------

    def set_screen(self, screen: str) -> None:
        """Retarget the monitor used for the next wallpaper launch."""
        self._screen = screen

    def start(self, wallpaper_path: str, audio_flag: str | None = None) -> None:
        """Launch ``linux-wallpaperengine`` for *wallpaper_path*."""
        self.stop()

        args: list[str] = [
            "--assets-dir", str(self._assets_dir),
            "--screen-root", self._screen,
            "--scaling", "fill",
        ]
        if audio_flag:
            args.append(audio_flag)
        args.append(wallpaper_path + "/")

        self._log(f"Ejecutando: linux-wallpaperengine {' '.join(args)}")

        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyReadStandardOutput.connect(self._on_output)
        proc.finished.connect(self._on_finished)
        proc.start("linux-wallpaperengine", args)
        self._process = proc

    def stop(self) -> None:
        """Kill the running process if any."""
        if self._process is not None and self._process.state() != QProcess.ProcessState.NotRunning:
            self._process.kill()
            self._process.waitForFinished(_STOP_TIMEOUT_MS)
            self._log("Wallpaper detenido.")
        self._process = None

    def is_running(self) -> bool:
        """Return *True* if the engine process is alive."""
        return (
            self._process is not None
            and self._process.state() != QProcess.ProcessState.NotRunning
        )

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_output(self) -> None:
        """Forward stdout to the output_received signal."""
        if self._process is not None:
            data = bytes(self._process.readAllStandardOutput()).decode(errors="ignore")
            self.output_received.emit(data.rstrip())

    def _on_finished(self, _exit_code: int, exit_status: QProcess.ExitStatus) -> None:
        """Emit the appropriate signal based on how the process ended."""
        if exit_status == QProcess.ExitStatus.CrashExit:
            self._log("El proceso de wallpaper crasheó inesperadamente.")
            self.crashed.emit()
        else:
            self._log("El proceso de wallpaper terminó.")
            self.finished_cleanly.emit()
