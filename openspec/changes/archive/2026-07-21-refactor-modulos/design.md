# Design: Refactor into SRP Modules

## Technical Approach

Extract 485-line `WallpaperSelector` into 10 files by dependency order: constants/models → business logic (no Qt) → QProcess wrapper (QtCore) → UI panels → orchestrator (MainWindow) → entrypoint. Zero behavior changes.

## Architecture Decisions

| Decision | Option | Tradeoff | Chosen |
|----------|--------|----------|--------|
| log() across modules | Callback `Callable[[str], None]` | Simple, explicit; default to `logger.info` | **Yes** |
| log() alternative: stdlib logging | Loses UI log_view output | Rejected |
| audio_flag() resolution | In MainWindow via `get_audio_state()` | Centralized where consumed | **Yes** |
| Coordination state | `_active_wallpaper_path`, `_process_crashed` in MainWindow | Tracks cross-module state | **Yes** |
| WallpaperEngineProcess | QObject (QtCore only), emits signals | Clean separation from MainWindow | **Yes** |
| Path injection via constructor | Business modules receive paths as constructor params | Testable without config.py; MainWindow passes values from config | **Yes** |

## Data Flow

```
wallpaper_selector.py → MainWindow.__init__()
  ├─ ConfigStore(), WallpaperRepository(workshop_dir, log), WallpaperEngineProcess(assets_dir, screen), AutostartManager(autostart_file, assets_dir, screen, log)
  ├─ LeftPanel(), RightPanel(), TrayIcon()
  ├─ _connect_signals()
  ├─ scan → filter → populate list
  └─ load_config → set_audio_state → select_by_path → apply
```

## Dependency Graph

```
config.py ← models.py
  ↓
config_store.py  wallpaper_repository.py  autostart.py
  ↓
wallpaper_engine.py (QtCore only)
  ↓
ui/left_panel.py  ui/right_panel.py  ui/tray.py
  ↓
ui/main_window.py (orchestrator)
  ↓
wallpaper_selector.py (entrypoint)
```

No circular imports. Clean acyclic tree.

## Module Contracts

### `config.py` — Constants only: WORKSHOP_DIR, ASSETS_DIR, SCREEN, CONFIG_DIR, CONFIG_FILE, AUTOSTART_FILE, APP_ICON_NAME, STYLE_FILE

### `models.py` — `@dataclass Wallpaper(path: str, title: str, type: str, preview: Path | None)`

### `config_store.py` — `ConfigStore.load() -> dict`, `ConfigStore.save(data: dict) -> None`. Uses `logger` directly (current code already does).

### `wallpaper_repository.py` — `WallpaperRepository(workshop_dir: Path, log_fn: Callable | None)`, `.scan() -> dict[str, Wallpaper]`, `.find_preview(folder: Path) -> Path | None`

### `autostart.py` — `AutostartManager(autostart_file: Path, assets_dir: Path, screen: str, log_fn: Callable | None)`, `.write(path: str, audio_flag: str | None) -> None`

### `wallpaper_engine.py` (QtCore only) — `WallpaperEngineProcess(QObject)` with signals `output_received(str)`, `crashed()`, `finished_cleanly()`. Constructor: `__init__(self, assets_dir: Path, screen: str, parent: QObject | None = None)`. Methods: `.start(path, audio_flag)`, `.stop()`, `.is_running() -> bool`. Builds args: --assets-dir, --screen-root, --scaling fill, optional audio flag, trailing path.

### `ui/left_panel.py` — `LeftPanel(QWidget)` with signals `apply_requested()`, `stop_requested()`, `autostart_requested()`, `minimize_requested()`, `selection_changed(str)`. Methods: `.populate(wallpapers, active_path)`, `.select_by_path(path)`, `.get_selected_path()`, `.set_audio_state(audio, silent)`, `.get_audio_state() -> tuple[bool, bool]`, `.set_active_highlight(path)`, `.clear_active_highlight()`. Filtering is internal.

### `ui/right_panel.py` — `RightPanel(QWidget)` with `.show_preview(path)`, `.set_status(html)`, `.append_log(msg)`.

### `ui/tray.py` — `TrayIcon(QSystemTrayIcon)` with signals `show_requested()`, `stop_requested()`, `quit_requested()`.

### `ui/main_window.py` — `MainWindow(QMainWindow)` orchestrates everything. Init order (critical): build UI → connect signals → scan wallpapers → populate list → filter → load config → restore audio → select → apply. Methods: `_connect_signals()`, `_apply_filter()`, `_apply_wallpaper()`, `_stop_wallpaper()`, `_set_autostart()`, `_update_status()`, `_audio_flag()`, `_load_config()`, `_save_config()`, `log(msg)`, `closeEvent()`, `quit_app()`, `show_window()`.

### `wallpaper_selector.py` — ≤20 LOC: QApplication, _load_stylesheet(), MainWindow(), app.exec().

## Edge Cases

1. **WORKSHOP_DIR missing**: scan returns {}, logs via callback
2. **CONFIG_FILE missing**: load returns {}, no apply
3. **Config refs missing wallpaper**: guard `if last in self._wallpapers` before select
4. **Engine crash**: `crashed` signal → `_process_crashed=True`, red status
5. **style.qss missing**: warning logged, app runs unstyled

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `config.py` | Create | Constants only |
| `models.py` | Create | Wallpaper dataclass |
| `config_store.py` | Create | JSON config load/save |
| `wallpaper_repository.py` | Create | Workshop directory scanning |
| `autostart.py` | Create | .desktop file generation |
| `wallpaper_engine.py` | Create | QProcess wrapper (QtCore) |
| `ui/__init__.py` | Create | Empty package init |
| `ui/left_panel.py` | Create | Search, filter, list, audio, buttons |
| `ui/right_panel.py` | Create | Preview, status, log |
| `ui/tray.py` | Create | System tray icon + menu |
| `ui/main_window.py` | Create | Orchestrator |
| `wallpaper_selector.py` | Modify | 485 → ~20 LOC |
| `AGENTS.md` | Modify | Add import rule |

## Threat Matrix

N/A — no routing, shell subprocess beyond existing QProcess, VCS/PR automation, or process-integration boundary.

## Migration / Rollout

No migration. `git checkout` + `rm -rf` of new files restores monolith.

## Open Questions

None.
