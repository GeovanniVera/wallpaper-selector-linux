"""Composition root — wires concrete adapters into the application service.

This is the only place where the hexagonal layers meet: adapters are
instantiated from config constants and injected into WallpaperService, which
is then handed to the Qt UI.
"""

from adapters.autostart import AutostartManager
from adapters.config_store import JsonConfigStore
from adapters.qt_engine import QtWallpaperEngine
from adapters.repository import WallpaperRepository
from adapters.screen_detector import SystemScreenDetector
from application.service import WallpaperService
from config import ASSETS_DIR, AUTOSTART_FILE, CONFIG_FILE, SCREEN, WORKSHOP_DIR


def build_application() -> tuple[WallpaperService, QtWallpaperEngine]:
    """Instantiate all adapters and return ``(service, engine)`` for the UI."""
    repository = WallpaperRepository(WORKSHOP_DIR)
    config_store = JsonConfigStore(CONFIG_FILE)
    engine = QtWallpaperEngine(ASSETS_DIR, SCREEN)
    autostart = AutostartManager(AUTOSTART_FILE, ASSETS_DIR, SCREEN)
    screen_detector = SystemScreenDetector()

    service = WallpaperService(
        repository=repository,
        config_store=config_store,
        engine=engine,
        autostart=autostart,
        screen_detector=screen_detector,
        default_screen=SCREEN,
    )
    return service, engine
