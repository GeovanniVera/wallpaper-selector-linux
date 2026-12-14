"""Tests for config.py path overrides and Steam library discovery."""

import importlib
import os
from pathlib import Path

import pytest

import config

_ENV_KEYS = (
    "HOME",
    "XDG_CONFIG_HOME",
    "XDG_DATA_HOME",
    "WALLPAPER_WORKSHOP_DIR",
    "WALLPAPER_ASSETS_DIR",
    "WALLPAPER_SCREEN",
)


def _clear_path_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture(autouse=True)
def _restore_config_module():
    """Reload ``config`` after each test so other modules see real values."""
    saved_env = {key: os.environ.get(key) for key in _ENV_KEYS}
    yield
    for key, value in saved_env.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    importlib.reload(config)


def test_defaults_discovered_from_steam_library(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    steam_root = fake_home / ".local" / "share" / "Steam"
    (steam_root / "steamapps" / "common" / "wallpaper_engine").mkdir(parents=True)
    workshop = steam_root / "steamapps" / "workshop" / "content" / "431960"
    workshop.mkdir(parents=True)
    extra_library = tmp_path / "ExtraLibrary"
    (extra_library / "steamapps").mkdir(parents=True)
    (steam_root / "steamapps" / "libraryfolders.vdf").write_text(
        '"libraryfolders"\n{\n'
        '\t"0"\n\t{\n\t\t"path"\t\t"' + str(extra_library) + '"\n\t}\n}\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))

    importlib.reload(config)

    assert config.WORKSHOP_DIR == workshop
    assert (
        config.ASSETS_DIR
        == steam_root / "steamapps" / "common" / "wallpaper_engine" / "assets"
    )
    assert config.SCREEN == "DP-2"


def test_neutral_fallback_without_steam(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))

    importlib.reload(config)

    neutral = fake_home / ".local" / "share" / "Steam"
    assert config.WORKSHOP_DIR == neutral / "steamapps" / "workshop" / "content" / "431960"
    assert (
        config.ASSETS_DIR
        == neutral / "steamapps" / "common" / "wallpaper_engine" / "assets"
    )


def test_paths_env_overrides_defaults(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    config_dir = tmp_path / "wallpaper-selector"
    config_dir.mkdir()
    (config_dir / "paths.env").write_text(
        "# comentario\n"
        "\n"
        'WALLPAPER_WORKSHOP_DIR="/data/workshop"\n'
        "WALLPAPER_ASSETS_DIR='/data/assets'\n"
        'WALLPAPER_SCREEN="HDMI-1"\n'
        "IGNORED_KEY=/tmp/ignored\n",
        encoding="utf-8",
    )

    importlib.reload(config)

    assert config.PATHS_ENV_FILE == config_dir / "paths.env"
    assert config.WORKSHOP_DIR == Path("/data/workshop")
    assert config.ASSETS_DIR == Path("/data/assets")
    assert config.SCREEN == "HDMI-1"


def test_existing_env_var_wins_over_paths_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    config_dir = tmp_path / "wallpaper-selector"
    config_dir.mkdir()
    (config_dir / "paths.env").write_text(
        'WALLPAPER_WORKSHOP_DIR="/from/file"\n'
        'WALLPAPER_SCREEN="from-file"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("WALLPAPER_SCREEN", "saved-screen")

    importlib.reload(config)

    assert config.WORKSHOP_DIR == Path("/from/file")
    assert config.SCREEN == "saved-screen"


def test_unreadable_paths_env_is_ignored(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    config_dir = tmp_path / "wallpaper-selector"
    config_dir.mkdir()
    # A directory where the file is expected must not break ``import config``.
    (config_dir / "paths.env").mkdir()

    importlib.reload(config)

    neutral = fake_home / ".local" / "share" / "Steam"
    assert config.WORKSHOP_DIR == neutral / "steamapps" / "workshop" / "content" / "431960"


def test_empty_paths_env_values_fall_back_to_defaults(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    config_dir = tmp_path / "wallpaper-selector"
    config_dir.mkdir()
    (config_dir / "paths.env").write_text(
        'WALLPAPER_WORKSHOP_DIR=""\n'
        "WALLPAPER_ASSETS_DIR=''\n"
        "WALLPAPER_SCREEN=\n",
        encoding="utf-8",
    )

    importlib.reload(config)

    neutral = fake_home / ".local" / "share" / "Steam"
    assert config.WORKSHOP_DIR == neutral / "steamapps" / "workshop" / "content" / "431960"
    assert (
        config.ASSETS_DIR
        == neutral / "steamapps" / "common" / "wallpaper_engine" / "assets"
    )
    assert config.SCREEN == "DP-2"


def test_empty_env_var_does_not_shadow_paths_env_or_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    config_dir = tmp_path / "wallpaper-selector"
    config_dir.mkdir()
    (config_dir / "paths.env").write_text(
        'WALLPAPER_WORKSHOP_DIR="/from/file"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("WALLPAPER_WORKSHOP_DIR", "")
    monkeypatch.setenv("WALLPAPER_SCREEN", "")

    importlib.reload(config)

    assert config.WORKSHOP_DIR == Path("/from/file")
    assert config.SCREEN == "DP-2"


def test_default_steam_root_still_checked_with_custom_xdg_data_home(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_path_env(monkeypatch)
    fake_home = tmp_path / "home"
    steam_root = fake_home / ".local" / "share" / "Steam"
    (steam_root / "steamapps" / "common" / "wallpaper_engine").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "custom-data"))

    importlib.reload(config)

    assert config.WORKSHOP_DIR == steam_root / "steamapps" / "workshop" / "content" / "431960"
    assert (
        config.ASSETS_DIR
        == steam_root / "steamapps" / "common" / "wallpaper_engine" / "assets"
    )
