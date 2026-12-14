"""Tests for WallpaperService using in-memory fake ports."""

from application.service import WallpaperService
from domain.entities import Wallpaper

WP = "/tmp/workshop/1111"
OTHER = "/tmp/workshop/2222"


class FakeConfigStore:
    def __init__(self) -> None:
        self.data: dict = {}

    def load(self) -> dict:
        return self.data

    def save(self, data: dict) -> bool:
        self.data = dict(data)
        return True


class FakeRepository:
    def __init__(self, wallpapers: dict[str, Wallpaper] | None = None) -> None:
        self._wallpapers = wallpapers or {}

    def scan(self) -> dict[str, Wallpaper]:
        return self._wallpapers


class FakeEngine:
    def __init__(self) -> None:
        self.started: list[tuple[str, str | None]] = []
        self.stopped = 0
        self.screen = "DP-2"

    def set_screen(self, screen: str) -> None:
        self.screen = screen

    def start(self, wallpaper_path: str, audio_flag: str | None = None) -> None:
        self.started.append((wallpaper_path, audio_flag))

    def stop(self) -> None:
        self.stopped += 1

    def is_running(self) -> bool:
        return False


class FakeAutostart:
    def __init__(self) -> None:
        self.screen = "DP-2"
        self.written: list[tuple[str, str | None]] = []

    def set_screen(self, screen: str) -> None:
        self.screen = screen

    def write(self, wallpaper_path: str, audio_flag: str | None = None) -> bool:
        self.written.append((wallpaper_path, audio_flag))
        return True


class FakeScreenDetector:
    def __init__(self, screens: list[str] | None = None) -> None:
        self.screens = screens or ["DP-2"]

    def detect_screens(self) -> list[str]:
        return self.screens

    def select_screen(self, saved: str | None, available: list[str], default: str) -> str:
        if saved and saved in available:
            return saved
        return default if default in available else (available[0] if available else default)


def make_service(**kwargs) -> tuple[WallpaperService, FakeEngine, FakeConfigStore, FakeAutostart]:
    config_store = kwargs.pop("config_store", FakeConfigStore())
    engine = kwargs.pop("engine", FakeEngine())
    autostart = kwargs.pop("autostart", FakeAutostart())
    repository = kwargs.pop("repository", FakeRepository({WP: Wallpaper(path=WP, title="A", type="video")}))
    detector = kwargs.pop("screen_detector", FakeScreenDetector())
    service = WallpaperService(
        repository=repository,
        config_store=config_store,
        engine=engine,
        autostart=autostart,
        screen_detector=detector,
        default_screen="DP-2",
    )
    return service, engine, config_store, autostart


def test_apply_starts_engine_and_tracks_active() -> None:
    service, engine, _, _ = make_service()

    service.apply(WP, "--silent")

    assert engine.started == [(WP, "--silent")]
    assert service.active_wallpaper_path == WP
    assert not service.process_crashed


def test_apply_stops_previous_before_start() -> None:
    service, engine, _, _ = make_service()

    service.apply(WP)
    service.apply(OTHER)

    assert engine.stopped == 2
    assert engine.started[-1] == (OTHER, None)


def test_stop_clears_state() -> None:
    service, engine, _, _ = make_service()
    service.apply(WP)

    service.stop()

    assert service.active_wallpaper_path is None
    assert engine.stopped == 2  # 1 implicit stop in apply + 1 explicit stop


def test_set_screen_retargets_engine_and_autostart() -> None:
    service, engine, _, autostart = make_service()

    service.set_screen("HDMI-1")

    assert service.screen == "HDMI-1"
    assert engine.screen == "HDMI-1"
    assert autostart.screen == "HDMI-1"


def test_restart_active_restarts_running_wallpaper() -> None:
    service, engine, _, _ = make_service()
    service.apply(WP)

    service.restart_active("--silent")

    assert engine.started[-1] == (WP, "--silent")


def test_restart_active_noop_when_nothing_running() -> None:
    service, engine, _, _ = make_service()

    service.restart_active()

    assert engine.started == []


def test_engine_crash_sets_flag() -> None:
    service, _, _, _ = make_service()
    service.apply(WP)

    service.on_engine_crashed()

    assert service.process_crashed


def test_engine_finished_clears_active() -> None:
    service, _, _, _ = make_service()
    service.apply(WP)

    service.on_engine_finished_cleanly()

    assert service.active_wallpaper_path is None


def test_set_autostart_uses_active_screen() -> None:
    service, _, _, autostart = make_service()
    service.set_screen("HDMI-1")

    service.set_autostart(WP, "--silent")

    assert autostart.written == [(WP, "--silent")]
    assert autostart.screen == "HDMI-1"


def test_save_config_persists_state() -> None:
    service, _, config_store, _ = make_service()
    service.apply(WP)
    service.set_screen("DP-1")

    service.save_config(True, False)

    assert config_store.data == {
        "last_wallpaper": WP,
        "audio_processing": True,
        "silent": False,
        "screen": "DP-1",
    }


def test_save_config_keeps_last_wallpaper_when_none_active() -> None:
    service, _, config_store, _ = make_service()
    config_store.data = {"last_wallpaper": WP}

    service.save_config(False, True)

    assert config_store.data["last_wallpaper"] == WP
    assert config_store.data["screen"] == "DP-2"


def test_select_initial_screen_uses_saved() -> None:
    service, engine, _, _ = make_service(screen_detector=FakeScreenDetector(["DP-1", "DP-2"]))

    service.select_initial_screen("DP-1", ["DP-1", "DP-2"])

    assert service.screen == "DP-1"
    assert engine.screen == "DP-1"


def test_scan_returns_repository_catalog() -> None:
    wallpapers = {WP: Wallpaper(path=WP, title="A", type="video")}
    service, _, _, _ = make_service(repository=FakeRepository(wallpapers))

    assert service.scan() == wallpapers


def test_load_config_returns_store_data() -> None:
    store = FakeConfigStore()
    store.data = {"screen": "DP-2"}
    service, _, _, _ = make_service(config_store=store)

    assert service.load_config() == {"screen": "DP-2"}


def test_detect_screens_returns_detector_result() -> None:
    service, _, _, _ = make_service(screen_detector=FakeScreenDetector(["DP-2", "HDMI-1"]))

    assert service.detect_screens() == ["DP-2", "HDMI-1"]


def test_resolve_audio_flag() -> None:
    assert WallpaperService.resolve_audio_flag(audio_processing=False, silent=True) == "--silent"
    assert WallpaperService.resolve_audio_flag(audio_processing=True, silent=True) == "--silent"
    assert (
        WallpaperService.resolve_audio_flag(audio_processing=False, silent=False)
        == "--no-audio-processing"
    )
    assert WallpaperService.resolve_audio_flag(audio_processing=True, silent=False) is None


