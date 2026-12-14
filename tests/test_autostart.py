"""Tests for the AutostartManager adapter."""

from pathlib import Path

from adapters.autostart import AutostartManager


def test_write_creates_desktop_file_with_screen(tmp_path: Path) -> None:
    target = tmp_path / "autostart" / "wallpaper-engine.desktop"
    manager = AutostartManager(
        autostart_file=target,
        assets_dir=Path("/assets"),
        screen="DP-2",
    )

    manager.write("/wp/123", "--silent")

    content = target.read_text()
    assert "Exec=linux-wallpaperengine --assets-dir \"/assets\" " in content
    assert "--screen-root DP-2" in content
    assert "--silent" in content
    assert '"/wp/123/"' in content


def test_set_screen_retargets_next_write(tmp_path: Path) -> None:
    target = tmp_path / "wallpaper-engine.desktop"
    manager = AutostartManager(autostart_file=target, assets_dir=Path("/assets"), screen="DP-2")

    manager.set_screen("HDMI-1")
    manager.write("/wp/1")

    assert "--screen-root HDMI-1" in target.read_text()


def test_write_without_audio_flag_omits_flag(tmp_path: Path) -> None:
    target = tmp_path / "wallpaper-engine.desktop"
    manager = AutostartManager(autostart_file=target, assets_dir=Path("/assets"), screen="DP-2")

    manager.write("/wp/1")

    assert "--silent" not in target.read_text()
