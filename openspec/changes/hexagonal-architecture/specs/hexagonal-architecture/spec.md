# Hexagonal Architecture Specification

## Purpose

Restructure the project into a ports & adapters (hexagonal) architecture: `domain/` (entities + ports), `application/` (service), `adapters/` (infrastructure), `bootstrap.py` (composition root), and a thin `ui/` layer. Zero behavior changes — same features, same UI, same runtime behavior.

## Constraints

### Requirement: Layer Boundaries

Dependencies point INWARD and the layers SHALL NOT be bypassed:

```
ui/  (Qt widgets, thin)  ──>  application/ + adapters/  ──>  domain/
domain/  (entities + ports) — zero dependencies
```

#### Scenario: domain is Qt-free

- GIVEN `domain/entities.py` and `domain/ports.py`
- WHEN `grep -r "PyQt6" domain/` runs
- THEN zero matches are returned

#### Scenario: application service is Qt-free

- GIVEN `application/service.py`
- WHEN `grep -r "PyQt6" application/` runs
- THEN zero matches are returned

#### Scenario: engine adapter is QtCore-only

- GIVEN `adapters/qt_engine.py`
- WHEN `grep -r "PyQt6.QtWidgets" adapters/` runs
- THEN zero matches are returned

### Requirement: Ports & Adapters

`domain/ports.py` SHALL define Protocol contracts for: `ConfigStorePort`, `WallpaperRepositoryPort`, `WallpaperEnginePort`, `AutostartPort`, `ScreenDetectorPort`. The `adapters/` layer SHALL implement every port, and `application/service.py` SHALL depend only on those Protocols.

#### Scenario: service works with fake ports

- GIVEN a `WallpaperService` wired with in-memory fake ports (config store, engine, autostart, repository, detector)
- WHEN `apply()`, `stop()`, `set_screen()`, `save_config()` are exercised
- THEN state transitions correctly without any Qt import

### Requirement: Coordination State in the Service

`WallpaperService` SHALL own `active_wallpaper_path`, `process_crashed`, and `screen`. `ui/main_window.py` SHALL NOT store these; it reads them from the service and renders.

#### Scenario: MainWindow delegates state

- GIVEN a `MainWindow(service, engine)`
- WHEN the user clicks "Aplicar"
- THEN `service.apply()` is invoked and the UI reads state back via service properties

### Requirement: Composition Root

`bootstrap.py` SHALL be the only module that instantiates adapters from config constants and injects them into `WallpaperService`. It SHALL return `(service, engine)` so the UI can connect engine Qt signals.

#### Scenario: build_application returns wired service and engine

- GIVEN `bootstrap.build_application()`
- WHEN it is called
- THEN it returns a `(WallpaperService, QtWallpaperEngine)` tuple whose engine is the same instance injected into the service

### Requirement: pytest Suite Without QApplication

`tests/` SHALL run with `pytest` and SHALL NOT require a `QApplication`. It SHALL cover: `JsonConfigStore` roundtrip, `WallpaperRepository` scan, `AutostartManager` desktop output, `SystemScreenDetector` parsers and `select_screen`, and `WallpaperService` use cases with fakes.

#### Scenario: pytest passes headless

- GIVEN the repository
- WHEN `pytest -q` runs
- THEN all tests pass without a display server

### Requirement: Behavior Parity

The refactored app SHALL preserve: filter/search, apply/stop, crash detection, autostart, refresh, minimize to tray, tray menu, quit, monitor selection UI, and config restore (`last_wallpaper`, `audio_processing`, `silent`, `screen`).

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|-------------|
| 1 | All existing features work identically | Manual test: apply, stop, crash, autostart, tray, refresh, monitor switch, restore |
| 2 | `domain/` and `application/` contain no `PyQt6` imports | `grep -r PyQt6 domain/ application/` returns nothing |
| 3 | No `PyQt6.QtWidgets` in `adapters/` | `grep -r PyQt6.QtWidgets adapters/` returns nothing |
| 4 | pytest suite passes without QApplication | `pytest -q` |
| 5 | All modules parse and compile | `python3 -m py_compile` over all `.py` files |
| 6 | `style.qss` unmodified | `git diff style.qss` returns nothing |

## Out of Scope

- Behavior changes or new features
- UI redesign
- Changes to `linux-wallpaperengine` command/flags
- Changes to the config.json key format
