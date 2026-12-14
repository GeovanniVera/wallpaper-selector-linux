# Proposal: hexagonal-architecture

## Intent

Migrate the project from a flat module layout (business modules beside UI modules) to a full ports & adapters (hexagonal) architecture with strict layer boundaries. The app must remain fully functional throughout and after the migration — same features, same UI, same runtime behavior.

## Scope

### In Scope

- New layers: `domain/` (entities + ports), `application/` (service), `adapters/` (concrete implementations), `bootstrap.py` (composition root)
- Move existing modules: `models.py` → `domain/entities.py`, `config_store.py` → `adapters/config_store.py`, `wallpaper_repository.py` → `adapters/repository.py`, `autostart.py` → `adapters/autostart.py`, `screen_detector.py` → `adapters/screen_detector.py`, `wallpaper_engine.py` → `adapters/qt_engine.py`
- New `application/service.py` absorbs the coordination state previously held by `MainWindow` (`_active_wallpaper_path`, `_process_crashed`, `_screen`)
- `ui/main_window.py` becomes a thin UI layer mapping signals to `WallpaperService`
- New pytest suite in `tests/` covering config store, repository, autostart, screen detector, and the service
- Update `AGENTS.md` with hexagonal layer rules
- Document the change in openspec (`spec`, `tasks`, `design`)

### Out of Scope

- Behavior changes, new features, or UI redesign
- Changes to `linux-wallpaperengine` command/flags
- Changes to `style.qss`
- Changes to config keys (`config.json` format is preserved: `last_wallpaper`, `audio_processing`, `silent`, `screen`)

## Capabilities

- **New**: `domain/` (entities, ports), `application/service.py`, `bootstrap.py`, `tests/`
- **Modified**: all existing modules (moved/rewired), `AGENTS.md`
- **Removed**: flat modules `models.py`, `config_store.py`, `wallpaper_repository.py`, `autostart.py`, `wallpaper_engine.py`, `screen_detector.py`

## Approach

1. Create `domain/entities.py` (Wallpaper) and `domain/ports.py` (Protocols)
2. Create `application/service.py` (WallpaperService: scan, apply, stop, screen, autostart, config, engine events)
3. Move adapters into `adapters/` implementing the ports
4. Create `bootstrap.py` (composition root with DI)
5. Rewire `ui/main_window.py` to delegate to the service; keep panels/tray unchanged
6. Update entrypoint, delete old modules, update `AGENTS.md`
7. Add pytest suite; document in openspec

**Key decisions**: Ports are `typing.Protocol`s. `WallpaperService` owns coordination state. `bootstrap.build_application()` returns `(service, engine)` so the UI can connect Qt signals. Engine adapter (`adapters/qt_engine.py`) is the only adapter allowed to use `PyQt6.QtCore`.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `domain/`, `application/`, `adapters/`, `bootstrap.py`, `tests/` | New | Hexagonal layers + tests |
| `ui/main_window.py` | Modified | Thin UI delegating to service |
| `ui/left_panel.py`, `ui/right_panel.py`, `ui/tray.py` | Minor | Import path only (Wallpaper from domain) |
| `wallpaper_selector.py` | Modified | Uses `bootstrap.build_application()` |
| `AGENTS.md` | Modified | Layer rules |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Signal wiring regression (engine events) | Medium | `bootstrap` returns the engine; `MainWindow` connects signals as before |
| Init order breaks config→screen→restore chain | Medium | Preserve exact order: config → screens → scan → populate → restore |
| Import cycles between layers | Low | Strict inward dependency: ui → application+adapters → domain |
| `QApplication`-free tests broken | Low | Service/adapters (except engine) are Qt-free; verified by tests + grep |

## Rollback Plan

`git checkout -- ui/ wallpaper_selector.py AGENTS.md` + re-create flat modules from git history (they are tracked).

## Success Criteria

- [ ] App runs and behaves identically (apply, stop, autostart, tray, refresh, quit, monitor switch, config restore)
- [ ] `pytest` suite passes without a `QApplication`
- [ ] `grep -r PyQt6 domain/ application/` returns nothing (except engine adapter in `adapters/`)
- [ ] `python3 -m py_compile` passes for all modules
- [ ] AGENTS.md documents layer rules
- [ ] `style.qss` unmodified
