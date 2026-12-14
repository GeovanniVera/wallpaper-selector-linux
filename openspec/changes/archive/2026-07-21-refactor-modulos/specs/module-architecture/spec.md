# Module Architecture Specification

## Purpose

Decompose the monolithic `WallpaperSelector` class into independent modules following Single Responsibility. Zero behavior changes — same features, same UI, same runtime behavior.

## Constraints

### Requirement: Business Module Isolation

The modules `config_store.py`, `wallpaper_repository.py`, `autostart.py`, and `config.py` SHALL NOT import anything from `PyQt6.QtWidgets`. These modules MUST be importable and exercisable with `pytest` without instantiating `QApplication`.

The module `wallpaper_engine.py` MAY depend on `PyQt6.QtCore` (QObject, QProcess, Signal) since it wraps system integration. A comment in the file SHOULD clarify this distinction.

#### Scenario: Business modules run without QApplication

- GIVEN `config_store.py`, `wallpaper_repository.py`, `autostart.py` exist as modules
- WHEN they are imported in a test with no `QApplication` instance
- THEN import succeeds and core functions execute without error

#### Scenario: No QtWidgets in business modules

- GIVEN the four business modules listed above
- WHEN `grep -r "PyQt6.QtWidgets"` runs across them
- THEN zero matches are returned

### Requirement: Module Interfaces

Each module SHALL expose a minimal, typed interface. The contracts below define the public API surface.

#### Scenario: ConfigStore load/save roundtrip

- GIVEN a `ConfigStore` instance and a dict `{"last_wallpaper": "/path", "audio_processing": true}`
- WHEN `save(data)` is called, then `load()` is called
- THEN the returned dict matches the original

#### Scenario: WallpaperRepository scan returns wallpapers

- GIVEN a `WallpaperRepository` instance and an existing `WORKSHOP_DIR`
- WHEN `scan()` is called
- THEN a `dict[str, Wallpaper]` is returned with title, type, and optional preview path

#### Scenario: AutostartManager writes desktop file

- GIVEN an `AutostartManager` instance with a valid path and audio flag
- WHEN `write(path, audio_flag)` is called
- THEN a `.desktop` file is written to `AUTOSTART_FILE` with the correct `Exec=` line

#### Scenario: WallpaperEngineProcess start/stop lifecycle

- GIVEN a `WallpaperEngineProcess` instance
- WHEN `start(path, audio_flag)` is called with a valid wallpaper path
- THEN the internal QProcess launches `linux-wallpaperengine` with correct args
- AND `is_running()` returns `True`
- WHEN `stop()` is called
- THEN the process terminates and `is_running()` returns `False`

### Requirement: UI Module Separation

UI modules (`ui/left_panel.py`, `ui/right_panel.py`, `ui/tray.py`, `ui/main_window.py`) SHALL encapsulate widget construction. Business logic modules SHALL NOT be instantiated inside UI widget classes. `MainWindow` is the ONLY class that wires UI signals to business module instances.

#### Scenario: LeftPanel emits signals, does not execute business logic

- GIVEN a `LeftPanel` instance
- WHEN the user clicks "Aplicar"
- THEN the `apply_requested` signal is emitted
- AND no business module method is called directly by LeftPanel

#### Scenario: RightPanel exposes display methods only

- GIVEN a `RightPanel` instance
- WHEN `show_preview(path)`, `set_status(msg)`, or `append_log(msg)` is called
- THEN the corresponding widget updates
- AND no signal is emitted for business logic execution

### Requirement: Entrypoint Minimalism

`wallpaper_selector.py` SHALL contain only: `QApplication` creation, stylesheet loading, `MainWindow` instantiation, and `app.exec()`. No business logic, no widget construction.

#### Scenario: Entrypoint file is under 30 lines

- GIVEN the refactored `wallpaper_selector.py`
- WHEN the file is read
- THEN it contains at most 30 lines of code
- AND no class definitions exist (only procedural entrypoint)

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|-------------|
| 1 | All existing features work identically | Manual test: search, filter, apply, stop, crash detection, autostart, tray, restore |
| 2 | No `PyQt6.QtWidgets` in business modules | `grep -r PyQt6.QtWidgets` returns nothing |
| 3 | Business modules testable without QApplication | `pytest` import check |
| 4 | `gga run` passes on all new/modified files | `gga run --no-cache` |
| 5 | `AGENTS.md` updated with import rule | Review file |
| 6 | `style.qss` unmodified | `git diff style.qss` returns nothing |

## Out of Scope

- Automated tests (separate spec)
- Behavior changes or new features
- Changes to `linux-wallpaperengine` command/flags
