"""Tests for the SystemScreenDetector adapter parsers and selection logic."""

from adapters.screen_detector import (
    SystemScreenDetector,
    _parse_kscreen_doctor,
    _parse_wlr_randr,
    _parse_xrandr,
)


# ----------------------------------------------------------------------
# Parsers
# ----------------------------------------------------------------------

def test_parse_xrandr_connected_only() -> None:
    output = (
        "Screen 0: minimum 8 x 8, current 1920 x 1080\n"
        "DP-2 connected primary 1920x1080+0+0 527mm x 296mm\n"
        "HDMI-1 disconnected (normal)\n"
    )
    assert _parse_xrandr(output) == ["DP-2"]


def test_parse_wlr_randr_skips_disabled() -> None:
    output = (
        "DP-2: 1920x1080@60.000Hz current 1920x1080@60.000Hz\n"
        "    pos: 0,0\n"
        "HDMI-A-1: disabled\n"
    )
    assert _parse_wlr_randr(output) == ["DP-2"]


def test_parse_kscreen_doctor_connected() -> None:
    output = (
        "Output: 1 DP-2 745a6548-e9f6-4f31-8feb-23d1de7e39d4\n"
        "\tenabled\n"
        "\tconnected\n"
        "\tpriority 1\n"
        "Output: 2 HDMI-1 deadbeef-0000-0000-0000-000000000000\n"
        "\tdisabled\n"
        "\tpriority 2\n"
    )
    assert _parse_kscreen_doctor(output) == ["DP-2"]


def test_parse_kscreen_doctor_strips_ansi_escapes() -> None:
    # Real ``kscreen-doctor -o`` output colorizes labels and states.
    output = (
        "\x1b[01;32mOutput: \x1b[0;0m1 DP-2 745a6548-e9f6-4f31-8feb-23d1de7e39b4\n"
        "\t\x1b[01;32menabled\x1b[0;0m\n"
        "\t\x1b[01;32mconnected\x1b[0;0m\n"
        "\t\x1b[01;32mpriority 1\x1b[0;0m\n"
    )
    assert _parse_kscreen_doctor(output) == ["DP-2"]


def test_parse_xrandr_strips_ansi_escapes() -> None:
    output = "\x1b[01;32mDP-2\x1b[0;0m connected primary 1920x1080+0+0\n"
    assert _parse_xrandr(output) == ["DP-2"]


def test_parse_wlr_randr_strips_ansi_escapes() -> None:
    output = "\x1b[01;32mDP-2\x1b[0;0m: 1920x1080@60.000Hz current\n"
    assert _parse_wlr_randr(output) == ["DP-2"]


def test_parse_kscreen_doctor_skips_connected_but_disabled() -> None:
    output = (
        "Output: 1 DP-2 745a6548-e9f6-4f31-8feb-23d1de7e39d4\n"
        "\tenabled\n"
        "\tconnected\n"
        "\tpriority 1\n"
        "Output: 2 HDMI-1 deadbeef-0000-0000-0000-000000000000\n"
        "\tconnected\n"
        "\tdisabled\n"
        "\tpriority 2\n"
    )
    assert _parse_kscreen_doctor(output) == ["DP-2"]


# ----------------------------------------------------------------------
# select_screen
# ----------------------------------------------------------------------

def test_select_screen_prefers_saved_when_available() -> None:
    detector = SystemScreenDetector()
    assert detector.select_screen("DP-1", ["DP-1", "DP-2"], "DP-2") == "DP-1"


def test_select_screen_falls_back_to_default() -> None:
    detector = SystemScreenDetector()
    assert detector.select_screen("DP-3", ["DP-2"], "DP-2") == "DP-2"


def test_select_screen_falls_back_to_first_detected() -> None:
    detector = SystemScreenDetector()
    assert detector.select_screen("DP-9", ["HDMI-1", "DP-2"], "DP-3") == "HDMI-1"


def test_select_screen_empty_available_uses_saved() -> None:
    detector = SystemScreenDetector()
    assert detector.select_screen("DP-2", [], "DP-2") == "DP-2"
