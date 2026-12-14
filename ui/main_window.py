"""Main window — thin UI layer that maps signals to the application service."""

from typing import Any

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QApplication, QMainWindow, QSplitter

from adapters.qt_engine import QtWallpaperEngine
from application.service import (
    CONFIG_KEY_AUDIO_PROCESSING,
    CONFIG_KEY_LAST_WALLPAPER,
    CONFIG_KEY_SCREEN,
    CONFIG_KEY_SILENT,
    WallpaperService,
)
from ui.left_panel import LeftPanel
from ui.right_panel import RightPanel
from ui.tray import TrayIcon

_WINDOW_WIDTH = 900
_WINDOW_HEIGHT = 600
_SPLITTER_SIZES = [350, 550]
_TRAY_NOTIFY_MS = 3000

_COLOR_RUNNING = "#a6e3a1"
_COLOR_CRASHED = "#f38ba8"
_COLOR_STOPPED = "#585b70"


class MainWindow(QMainWindow):
    """Wires UI signals to WallpaperService use cases and renders its state."""

    def __init__(self, service: WallpaperService, engine: QtWallpaperEngine) -> None:
        super().__init__()
        self.setWindowTitle("Wallpaper Selector")
        self.resize(_WINDOW_WIDTH, _WINDOW_HEIGHT)

        self._service = service
        self._engine = engine

        self._build_ui()
        self._connect_signals()

        # --- init order: config → screens → scan → populate → restore ---
        config_data = service.load_config()
        screens = service.detect_screens()
        screen = service.select_initial_screen(config_data.get(CONFIG_KEY_SCREEN), screens)
        self._left.set_screens(screens, screen)

        wallpapers = service.scan()
        self._left.populate(wallpapers)
        self._restore_config(config_data)

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self._left = LeftPanel()
        self._right = RightPanel()

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._left)
        splitter.addWidget(self._right)
        splitter.setSizes(_SPLITTER_SIZES)
        self.setCentralWidget(splitter)

        self._tray = TrayIcon(self)

    def _connect_signals(self) -> None:
        # left panel → window
        self._left.apply_requested.connect(self._apply_wallpaper)
        self._left.stop_requested.connect(self._stop_wallpaper)
        self._left.autostart_requested.connect(self._set_autostart)
        self._left.minimize_requested.connect(self.hide)
        self._left.refresh_requested.connect(self._refresh_wallpapers)
        self._left.quit_requested.connect(self._quit_app)
        self._left.selection_changed.connect(self._on_selection_changed)
        self._left.screen_changed.connect(self._on_screen_changed)

        # engine adapter → window
        self._engine.output_received.connect(self._right.append_log)
        self._engine.crashed.connect(self._on_engine_crashed)
        self._engine.finished_cleanly.connect(self._on_engine_finished)

        # tray → window
        self._tray.show_requested.connect(self._show_window)
        self._tray.stop_requested.connect(self._stop_wallpaper)
        self._tray.quit_requested.connect(self._quit_app)

    # ------------------------------------------------------------------
    # Config restore
    # ------------------------------------------------------------------

    def _restore_config(self, data: dict[str, Any]) -> None:
        """Re-apply the last wallpaper and audio state from saved config."""
        if not data:
            return

        self._left.set_audio_state(
            data.get(CONFIG_KEY_AUDIO_PROCESSING, False),
            data.get(CONFIG_KEY_SILENT, False),
        )
        last = data.get(CONFIG_KEY_LAST_WALLPAPER)
        if last and self._left.get_wallpaper(last) is not None:
            self._left.select_by_path(last)
            self._apply_wallpaper()

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _audio_flag(self) -> str | None:
        """Compute the engine audio flag from current UI audio checkboxes."""
        audio, silent = self._left.get_audio_state()
        return self._service.resolve_audio_flag(audio, silent)

    def _apply_wallpaper(self) -> None:
        """Launch linux-wallpaperengine for the currently selected wallpaper."""
        path = self._left.get_selected_path()
        if path is None:
            return
        self._service.apply(path, self._audio_flag())
        self._left.set_active_highlight(path)
        self._save_config()
        self._update_status()

    def _stop_wallpaper(self) -> None:
        """Stop the running engine and reset state."""
        self._service.stop()
        self._left.clear_active_highlight()
        self._update_status()

    def _set_autostart(self) -> None:
        """Write the autostart .desktop file for the selected wallpaper."""
        path = self._left.get_selected_path()
        if path is None:
            self._right.append_log("Selecciona un wallpaper primero.")
            return
        if not self._service.set_autostart(path, self._audio_flag()):
            self._right.append_log("Error: no se pudo guardar el archivo de autostart.")

    def _on_selection_changed(self, path: str) -> None:
        """Update the preview when the user selects a different wallpaper."""
        info = self._left.get_wallpaper(path)
        if info is not None and info.preview is not None:
            self._right.show_preview(str(info.preview))
        else:
            self._right.show_no_preview()

    def _on_screen_changed(self, screen: str) -> None:
        """Retarget the service to *screen*, restarting the active wallpaper."""
        self._service.set_screen(screen)
        self._save_config()
        if self._service.active_wallpaper_path is not None:
            self._service.restart_active(self._audio_flag())
            self._right.append_log(f"Monitor cambiado a {screen}; reiniciando wallpaper.")
        else:
            self._right.append_log(f"Monitor seleccionado: {screen}")
        self._update_status()

    def _on_engine_crashed(self) -> None:
        self._service.on_engine_crashed()
        self._update_status()

    def _on_engine_finished(self) -> None:
        had_active = self._service.active_wallpaper_path is not None
        self._service.on_engine_finished_cleanly()
        if had_active:
            self._left.clear_active_highlight()
        self._update_status()

    def _show_window(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def _refresh_wallpapers(self) -> None:
        """Rescan the workshop directory and rebuild the wallpaper list."""
        wallpapers = self._service.scan()
        self._left.populate(wallpapers, self._service.active_wallpaper_path)

    def _quit_app(self) -> None:
        self._service.stop()
        self._tray.hide()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def closeEvent(self, event: QCloseEvent) -> None:  # type: ignore[override]
        """Minimize to tray instead of quitting."""
        event.ignore()
        self.hide()
        self._tray.showMessage(
            "Wallpaper Selector",
            "La app sigue activa en la bandeja del sistema.",
            self._tray.MessageIcon.Information,
            _TRAY_NOTIFY_MS,
        )

    # ------------------------------------------------------------------
    # Status indicator
    # ------------------------------------------------------------------

    def _save_config(self) -> None:
        """Persist audio state and current monitor through the service."""
        audio, silent = self._left.get_audio_state()
        self._service.save_config(audio, silent)

    def _update_status(self) -> None:
        """Refresh the HTML status label based on service state."""
        active = self._service.active_wallpaper_path
        if active and not self._service.process_crashed:
            info = self._left.get_wallpaper(active)
            title = info.title if info else active
            html = (
                f'<span style="color:{_COLOR_RUNNING};">&#9679;</span> '
                f'Reproduciendo: <b>{title}</b> en {self._service.screen}'
            )
        elif self._service.process_crashed:
            html = (
                f'<span style="color:{_COLOR_CRASHED};">&#9679;</span> '
                f'<span style="color:{_COLOR_CRASHED};">Detenido (crash)</span>'
            )
        else:
            html = f'<span style="color:{_COLOR_STOPPED};">&#9679;</span> Detenido'
        self._right.set_status(html)
