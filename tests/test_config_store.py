"""Tests for the JsonConfigStore adapter."""

from pathlib import Path

from adapters.config_store import JsonConfigStore


def test_load_missing_file_returns_empty(tmp_path: Path) -> None:
    store = JsonConfigStore(tmp_path / "nope" / "config.json")
    assert store.load() == {}


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    store = JsonConfigStore(tmp_path / "config.json")
    data = {"last_wallpaper": "/path", "audio_processing": True, "screen": "DP-2"}
    store.save(data)
    assert store.load() == data


def test_load_corrupt_file_returns_empty(tmp_path: Path) -> None:
    config_file = tmp_path / "config.json"
    config_file.write_text("{not valid json")
    store = JsonConfigStore(config_file)
    assert store.load() == {}
