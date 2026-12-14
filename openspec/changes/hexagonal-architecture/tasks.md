# Tasks: hexagonal-architecture

## 1. Domain layer

- [x] 1.1 Create `domain/__init__.py` and `domain/entities.py` (Wallpaper dataclass)
- [x] 1.2 Create `domain/ports.py` with Protocols: ConfigStorePort, WallpaperRepositoryPort, WallpaperEnginePort, AutostartPort, ScreenDetectorPort

## 2. Application layer

- [x] 2.1 Create `application/__init__.py` and `application/service.py` (WallpaperService, Qt-free)
- [x] 2.2 Service owns coordination state: active path, crash flag, screen
- [x] 2.3 Service methods: scan, detect_screens, select_initial_screen, set_screen, apply, stop, restart_active, set_autostart, on_engine_crashed, on_engine_finished_cleanly, load_config, save_config

## 3. Adapters layer

- [x] 3.1 Move `config_store.py` → `adapters/config_store.py` (JsonConfigStore)
- [x] 3.2 Move `wallpaper_repository.py` → `adapters/repository.py` (WallpaperRepository)
- [x] 3.3 Move `autostart.py` → `adapters/autostart.py` (AutostartManager)
- [x] 3.4 Move `screen_detector.py` → `adapters/screen_detector.py` (SystemScreenDetector)
- [x] 3.5 Move `wallpaper_engine.py` → `adapters/qt_engine.py` (QtWallpaperEngine, QtCore-only)

## 4. Composition root

- [x] 4.1 Create `bootstrap.py` with `build_application() -> (WallpaperService, QtWallpaperEngine)`

## 5. UI layer

- [x] 5.1 Rewire `ui/main_window.py` to delegate to WallpaperService (thin UI)
- [x] 5.2 Update `ui/left_panel.py` import to `domain.entities` + add `get_wallpaper()`
- [x] 5.3 Update entrypoint `wallpaper_selector.py` to use `bootstrap.build_application()`

## 6. Cleanup & docs

- [x] 6.1 Delete obsolete root modules (models.py, config_store.py, wallpaper_repository.py, autostart.py, wallpaper_engine.py, screen_detector.py)
- [x] 6.2 Update `AGENTS.md` with hexagonal layer rules
- [x] 6.3 Create openspec change docs (proposal, spec, design, tasks)

## 7. Tests

- [x] 7.1 Install pytest (venv or system)
- [x] 7.2 Write `tests/test_config_store.py`
- [x] 7.3 Write `tests/test_repository.py`
- [x] 7.4 Write `tests/test_autostart.py`
- [x] 7.5 Write `tests/test_screen_detector.py`
- [x] 7.6 Write `tests/test_service.py`
- [x] 7.7 Run `pytest -q` and get all green

## 8. Validation

- [x] 8.1 `python3 -m py_compile` over all modules
- [x] 8.2 `grep -r PyQt6 domain/ application/` → zero matches
- [x] 8.3 `grep -r PyQt6.QtWidgets adapters/` → zero matches
- [x] 8.4 Code review passes; `style.qss` unmodified
