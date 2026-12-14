# Proposal: Refactor into SRP Modules

## Intent

`wallpaper_selector.py` (485 LOC) handles UI, scanning, QProcess, config, autostart, tray, filtering, and status in one class. Violates SRP and blocks testability. Refactor into independent modules with zero behavior changes.

## Scope

### In Scope

- `config.py` (constants), `models.py` (Wallpaper dataclass)
- `config_store.py`, `wallpaper_repository.py`, `autostart.py` (business logic, no Qt)
- `wallpaper_engine.py` (QProcess wrapper, QtCore only)
- `ui/left_panel.py`, `ui/right_panel.py`, `ui/tray.py`, `ui/main_window.py`
- Reduce `wallpaper_selector.py` to ~20 LOC entrypoint
- Update `AGENTS.md` with import rule

### Out of Scope

- No tests, no behavior changes, no UI changes
- No changes to `style.qss` or `linux-wallpaperengine` logic

## Capabilities

- **New**: None (pure structural refactor)
- **Modified**: None (all behavior preserved)

## Approach

Sequential extraction by dependency:

1. Foundation: `config.py`, `models.py`
2. Business: `config_store.py`, `wallpaper_repository.py`, `autostart.py`
3. Process: `wallpaper_engine.py` (QtCore, not QtWidgets)
4. UI: `ui/left_panel.py`, `ui/right_panel.py`, `ui/tray.py`, `ui/main_window.py`
5. Entrypoint: reduce `wallpaper_selector.py`
6. Cleanup: `AGENTS.md`, `gga run`

**Key decisions**: Engine uses QtCore (not QtWidgets). `log()` becomes callback (`Callable[[str], None]`). `audio_flag()` resolution stays in MainWindow. Coordination state (`_active_wallpaper_path`, `_process_crashed`) stays in MainWindow.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `wallpaper_selector.py` | Modified | 485 → ~20 LOC |
| `config.py`, `models.py` | New | Foundation layer |
| `config_store.py`, `wallpaper_repository.py`, `autostart.py` | New | Business logic (no Qt) |
| `wallpaper_engine.py` | New | QProcess wrapper |
| `ui/*.py` (4 files) | New | Panel/tray/mainwindow |
| `AGENTS.md` | Modified | Add import rule |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Init order breaks config→apply chain | Medium | Preserve exact call order in MainWindow.__init__ |
| Signal wiring regression | Low | Extract signals as-is, reconnect identically |
| Circular imports | Low | Clean tree: models/config → engine → UI |

## Rollback Plan

Single `git checkout` + `rm -rf` of new files restores the monolith.

## Success Criteria

- [ ] All features work identically (search, filter, apply, stop, crash, autostart, tray, restore)
- [ ] `grep -r PyQt6.QtWidgets config_store.py wallpaper_repository.py autostart.py` returns nothing
- [ ] Business modules importable without QApplication
- [ ] `gga run` passes; `style.qss` unmodified
