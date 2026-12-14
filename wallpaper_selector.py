#!/usr/bin/env python3
"""Wallpaper Selector — entry point."""

import logging
import sys

from PyQt6.QtCore import QFile, QTextStream
from PyQt6.QtWidgets import QApplication

from bootstrap import build_application
from config import STYLE_FILE
from ui.main_window import MainWindow

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
_logger = logging.getLogger(__name__)


def _load_stylesheet() -> None:
    """Load the QSS stylesheet if it exists."""
    if not STYLE_FILE.exists():
        return
    qss_file = QFile(str(STYLE_FILE))
    if qss_file.open(QFile.OpenModeFlag.ReadOnly | QFile.OpenModeFlag.Text):
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(QTextStream(qss_file).readAll())
        qss_file.close()
    else:
        _logger.warning("No se pudo abrir %s: la app correrá sin estilos", STYLE_FILE)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    _load_stylesheet()
    service, engine = build_application()
    win = MainWindow(service, engine)
    win.show()
    sys.exit(app.exec())
