# Tasks: Refactor into SRP Modules

## Review Workload Forecast

| Field | Value |
|-------|-------|
| Estimated changed lines | ~600 |
| 400-line budget risk | High |
| Chained PRs recommended | Yes |
| Suggested split | PR 1 (foundation + business) → PR 2 (engine + UI panels) → PR 3 (orchestrator + entrypoint + cleanup) |
| Delivery strategy | single-pr |
| Chain strategy | pending |

Decision needed before apply: Yes
Chained PRs recommended: Yes
Chain strategy: stacked-to-main
400-line budget risk: High

### Suggested Work Units

| Unit | Goal | Likely PR | Focused test command | Runtime harness | Rollback boundary |
|------|------|-----------|----------------------|-----------------|-------------------|
| 1 | Foundation + business modules (no Qt dependency) | PR 1 | `grep -r "PyQt6.QtWidgets" config.py models.py config_store.py wallpaper_repository.py autostart.py` → zero matches | `python -c "from config_store import ConfigStore; print(ConfigStore(...))"` | config.py, models.py, config_store.py, wallpaper_repository.py, autostart.py |
| 2 | Engine + UI panels | PR 2 | `python -c "from wallpaper_engine import WallpaperEngineProcess; print('ok')"` | Manual: launch app, verify panels render | wallpaper_engine.py, ui/__init__.py, ui/left_panel.py, ui/right_panel.py, ui/tray.py |
| 3 | Orchestrator + entrypoint + cleanup | PR 3 | `gga run --no-cache` | Full manual test: search, filter, apply, stop, autostart, tray, close, restore | ui/main_window.py, wallpaper_selector.py, AGENTS.md |

## Phase 1: Foundation

- [x] 1.1 Create `config.py` with all constants (WORKSHOP_DIR, ASSETS_DIR, SCREEN, CONFIG_DIR, CONFIG_FILE, AUTOSTART_FILE, APP_ICON_NAME, STYLE_FILE). ~15 LOC
- [x] 1.2 Create `models.py` with `@dataclass Wallpaper(path: str, title: str, type: str, preview: Path | None)`. ~10 LOC
- [x] 1.3 Verify: `grep -r "PyQt6" config.py models.py` returns nothing.

## Phase 2: Business Modules

- [x] 2.1 Create `config_store.py` — `ConfigStore` class with `load() -> dict` and `save(data)`. Constructor takes `config_file: Path`. Uses stdlib only. ~35 LOC
- [x] 2.2 Create `wallpaper_repository.py` — `WallpaperRepository(workshop_dir: Path, log: Callable | None)` with `scan() -> dict[str, Wallpaper]` and `find_preview(folder)`. Extracts from `load_wallpapers` + `find_preview`. ~45 LOC
- [x] 2.3 Create `autostart.py` — `AutostartManager(autostart_file, assets_dir, screen, log)` with `write(path, audio_flag)`. Extracts from `set_autostart`. ~30 LOC
- [x] 2.4 Verify: `grep -r "PyQt6.QtWidgets" config_store.py wallpaper_repository.py autostart.py` returns zero matches.

## Phase 3: Process Layer

- [x] 3.1 Create `wallpaper_engine.py` — `WallpaperEngineProcess(QObject)` with signals `output_received(str)`, `crashed()`, `finished_cleanly()`. Constructor: `(assets_dir, screen, parent)`. Methods: `start(path, audio_flag)`, `stop()`, `is_running()`. QtCore only. Add comment explaining QtWidgets exclusion. ~55 LOC
- [x] 3.2 Verify: `grep -r "PyQt6.QtWidgets" wallpaper_engine.py` returns nothing.

## Phase 4: UI Modules

- [x] 4.1 Create `ui/__init__.py` (empty). Create `ui/` directory.
- [x] 4.2 Create `ui/left_panel.py` — `LeftPanel(QWidget)` with signals `apply_requested()`, `stop_requested()`, `autostart_requested()`, `minimize_requested()`, `selection_changed(str)`. Methods: `populate(wallpapers, active_path)`, `select_by_path(path)`, `get_selected_path()`, `set_audio_state(audio, silent)`, `get_audio_state()`, `set_active_highlight(path)`, `clear_active_highlight()`. Internal filtering. ~120 LOC
- [x] 4.3 Create `ui/right_panel.py` — `RightPanel(QWidget)` with `show_preview(path)`, `set_status(html)`, `append_log(msg)`. ~45 LOC
- [x] 4.4 Create `ui/tray.py` — `TrayIcon(QSystemTrayIcon)` with signals `show_requested()`, `stop_requested()`, `quit_requested()`. ~40 LOC
- [x] 4.5 Verify: panels importable, no business logic in widget classes.

## Phase 5: Orchestrator + Entrypoint

- [x] 5.1 Create `ui/main_window.py` — `MainWindow(QMainWindow)` wiring all modules. Init order: build UI → connect signals → scan → populate → filter → load config → restore → apply. Coordination state stays here: `_active_wallpaper_path`, `_process_crashed`. ~180 LOC
- [x] 5.2 Rewrite `wallpaper_selector.py` to ≤20 LOC entrypoint: QApplication, `_load_stylesheet()`, `MainWindow()`, `app.exec()`. ~20 LOC
- [x] 5.3 Verify: app launches, all features work (search, filter, apply, stop, autostart, tray, close-to-tray, restore).

## Phase 6: Cleanup

- [x] 6.1 Update `AGENTS.md` — add import rule: business modules (`config.py`, `models.py`, `config_store.py`, `wallpaper_repository.py`, `autostart.py`) SHALL NOT import `PyQt6.QtWidgets`.
- [x] 6.2 Verify: `gga run --no-cache` passes. `git diff style.qss` returns nothing.
