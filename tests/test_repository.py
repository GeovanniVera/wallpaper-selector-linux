"""Tests for the WallpaperRepository adapter."""

import json
from pathlib import Path

from adapters.repository import WallpaperRepository


def _make_item(root: Path, folder: str, title: str, wtype: str, with_preview: bool = False) -> Path:
    item_dir = root / folder
    item_dir.mkdir(parents=True)
    (item_dir / "project.json").write_text(
        json.dumps({"title": title, "type": wtype}), encoding="utf-8",
    )
    if with_preview:
        (item_dir / "preview.jpg").write_bytes(b"fake-jpeg")
    return item_dir


def test_scan_missing_dir_returns_empty(tmp_path: Path) -> None:
    repo = WallpaperRepository(tmp_path / "missing")
    assert repo.scan() == {}


def test_scan_returns_wallpapers(tmp_path: Path) -> None:
    _make_item(tmp_path, "1111", "Neon City", "video", with_preview=True)
    _make_item(tmp_path, "2222", "Forest", "scene")

    repo = WallpaperRepository(tmp_path)
    result = repo.scan()

    assert len(result) == 2
    video = result[str(tmp_path / "1111")]
    assert video.title == "Neon City"
    assert video.type == "video"
    assert video.preview is not None
    assert result[str(tmp_path / "2222")].preview is None


def test_scan_falls_back_to_folder_name(tmp_path: Path) -> None:
    item_dir = tmp_path / "9999"
    item_dir.mkdir()
    (item_dir / "project.json").write_text("{broken", encoding="utf-8")

    repo = WallpaperRepository(tmp_path)
    result = repo.scan()
    assert result[str(item_dir)].title == "9999"
