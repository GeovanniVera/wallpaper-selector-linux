# Quit & Refresh Buttons Specification

## Purpose

Add "Salir" and "Refrescar" buttons to LeftPanel, wiring them to existing quit and scan logic via the established signal pattern.

## Requirements

### Requirement: REQ-QUIT-01 — Quit Button Existence

LeftPanel SHALL have a "Salir" QPushButton. The button SHALL emit a `quit_requested` pyqtSignal when clicked. MainWindow SHALL connect `quit_requested` to its existing `_quit_app()` slot.

#### Scenario: Quit button emits signal

- GIVEN a LeftPanel instance
- WHEN the user clicks "Salir"
- THEN `quit_requested` is emitted exactly once

#### Scenario: Signal connected to MainWindow

- GIVEN MainWindow has instantiated LeftPanel and called `_connect_signals()`
- WHEN `quit_requested` fires
- THEN `MainWindow._quit_app()` executes

### Requirement: REQ-QUIT-02 — Quit Behavior

Clicking "Salir" SHALL stop the wallpaper engine process, hide the tray icon, and terminate the QApplication. No confirmation dialog SHALL be shown.

#### Scenario: Full shutdown sequence

- GIVEN a running wallpaper engine and visible tray icon
- WHEN the user clicks "Salir"
- THEN `_engine.stop()` is called
- AND `_tray.hide()` is called
- AND `QApplication.quit()` is called

#### Scenario: Quit with no engine running

- GIVEN no wallpaper engine is running
- WHEN the user clicks "Salir"
- THEN the application terminates without error

### Requirement: REQ-QUIT-03 — Quit Button Layout

The "Salir" button SHALL occupy its own horizontal row (Row 3) below the minimize/refresh row.

#### Scenario: Button placement

- GIVEN the LeftPanel layout
- WHEN the UI is built
- THEN "Salir" is in a separate QHBoxLayout added after the Row 2 layout
- AND no other button shares Row 3

### Requirement: REQ-REFRESH-01 — Refresh Button Existence

LeftPanel SHALL have a "Refrescar" QPushButton. The button SHALL emit a `refresh_requested` pyqtSignal when clicked. MainWindow SHALL connect `refresh_requested` to a new `_refresh_wallpapers()` slot.

#### Scenario: Refresh button emits signal

- GIVEN a LeftPanel instance
- WHEN the user clicks "Refrescar"
- THEN `refresh_requested` is emitted exactly once

#### Scenario: Signal connected to MainWindow

- GIVEN MainWindow has called `_connect_signals()`
- WHEN `refresh_requested` fires
- THEN `MainWindow._refresh_wallpapers()` executes

### Requirement: REQ-REFRESH-02 — Refresh Behavior

Clicking "Refrescar" SHALL call `WallpaperRepository.scan()` and pass the result to `LeftPanel.populate(wallpapers, active_path)`. The currently active wallpaper SHALL retain its bold highlight after refresh.

#### Scenario: Refresh with active wallpaper

- GIVEN a wallpaper is currently active (`_active_wallpaper_path` is set)
- WHEN the user clicks "Refrescar"
- THEN `_repo.scan()` is called
- AND `_left.populate(result, _active_wallpaper_path)` is called
- AND the active item remains bold in the list

#### Scenario: Refresh with no active wallpaper

- GIVEN no wallpaper is active
- WHEN the user clicks "Refrescar"
- THEN `_left.populate(result, None)` is called
- AND no item is bold

### Requirement: REQ-REFRESH-03 — Refresh Button Layout

The "Refrescar" button SHALL share Row 2 with "Minimizar a bandeja".

#### Scenario: Row 2 contains both buttons

- GIVEN the LeftPanel layout
- WHEN the UI is built
- THEN Row 2's QHBoxLayout contains both "Refrescar" and "Minimizar a bandeja"

### Requirement: REQ-REGRESSION — No Existing Regression

All existing buttons (Aplicar, Detener, Fijar como autostart, Minimizar) SHALL continue working. Tray icon menu items SHALL continue working. `closeEvent` SHALL still minimize to tray.

#### Scenario: Existing buttons unaffected

- GIVEN the modified LeftPanel
- WHEN each existing button is clicked
- THEN the corresponding signal is emitted and behavior is unchanged

#### Scenario: closeEvent still minimizes

- GIVEN a visible MainWindow
- WHEN the window close event fires
- THEN the window hides and a tray notification appears
- AND the application does NOT quit

#### Scenario: Tray quit still works

- GIVEN the tray icon is visible
- WHEN "Salir" is selected from the tray context menu
- THEN `_quit_app()` executes (same path as the panel button)
