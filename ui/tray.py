"""System-tray icon with context menu."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from config import APP_ICON_NAME


class TrayIcon(QSystemTrayIcon):
    """Minimal tray icon that exposes signals for MainWindow to handle."""

    show_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(QIcon.fromTheme(APP_ICON_NAME), parent)
        self.setToolTip("Wallpaper Selector")

        tray_menu = QMenu()
        show_action = tray_menu.addAction("Abrir selector")
        show_action.triggered.connect(self.show_requested.emit)
        stop_action = tray_menu.addAction("Detener wallpaper")
        stop_action.triggered.connect(self.stop_requested.emit)
        tray_menu.addSeparator()
        quit_action = tray_menu.addAction("Salir")
        quit_action.triggered.connect(self.quit_requested.emit)

        self.setContextMenu(tray_menu)
        self.activated.connect(self._on_activated)
        self.show()

    # ------------------------------------------------------------------

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """Toggle window visibility on single click."""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            owner = self.parent()
            if not isinstance(owner, QWidget):
                return
            if owner.isVisible():
                owner.hide()
            else:
                owner.show()
                owner.raise_()
                owner.activateWindow()
