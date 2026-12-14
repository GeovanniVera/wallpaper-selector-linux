# Design: hexagonal-architecture

## Technical Approach

Restructure the flat module layout into a ports & adapters (hexagonal) architecture with strict inward dependency direction. Business logic moves into `domain/` (entities + ports) and `application/` (service); infrastructure moves into `adapters/`; a composition root (`bootstrap.py`) wires everything; `ui/` becomes a thin rendering layer.

## Architecture Decisions

| Decision | Option | Tradeoff | Chosen |
|----------|--------|----------|--------|
| Port definitions | `typing.Protocol` in `domain/ports.py` | Structural typing, no runtime deps, easy fakes in tests | **Yes** |
| Coordination state | Owned by `WallpaperService` | UI stays stateless; tested via service | **Yes** |
| Engine Qt signal wiring | `bootstrap` returns `(service, engine)` | UI connects signals without reaching into internals | **Yes** |
| Engine adapter | `adapters/qt_engine.py`, QtCore-only | Only adapter that needs Qt; kept isolated from tests | **Yes** |
| `adapters/__init__.py` | Docstring only, no eager re-exports | Importing any adapter never requires PyQt6 | **Yes** |
| DI | Constructor injection via composition root | Explicit, testable, single wiring point | **Yes** |
| Audio state | Still owned by LeftPanel checkboxes | Passed into service on apply/save | **Yes** |

## Data Flow

```
wallpaper_selector.py
  └─ bootstrap.build_application() → (WallpaperService, QtWallpaperEngine)
       ├─ WallpaperRepository(WORKSHOP_DIR)
       ├─ JsonConfigStore(CONFIG_FILE)
       ├─ QtWallpaperEngine(ASSETS_DIR, SCREEN)
       ├─ AutostartManager(AUTOSTART_FILE, ASSETS_DIR, SCREEN)
       └─ SystemScreenDetector()
  └─ MainWindow(service, engine)
       ├─ service.load_config() → select_initial_screen() → scan() → populate → restore
       ├─ signals: LeftPanel → service methods → render state
       └─ engine signals (output/crash/finished) → right panel / service state
```

## Dependency Graph

```
domain/entities.py  domain/ports.py        (zero deps)
      ↑                    ↑
application/service.py ────┘               (Qt-free)
      ↑                    ↑
adapters/*.py ─────────────┘               (implement ports)
      ↑                    ↑
bootstrap.py (composition root)
      ↑
ui/  →  wallpaper_selector.py
```

No circular imports. Dependencies point strictly inward.

## Ports → Adapters Map

```
                        domain/ports.py
   ┌────────────────────────────────────────────────────┐
   │  ConfigStorePort    WallpaperRepositoryPort        │
   │  WallpaperEnginePort  AutostartPort                 │
   │  ScreenDetectorPort                                 │
   └──────┬───────┬───────┬───────┬───────┬─────────────┘
          │       │       │       │       │
          ▼       ▼       ▼       ▼       ▼
   ┌────────────────────────────────────────────────────┐
   │                    adapters/                       │
   │  JsonConfigStore      WallpaperRepository          │
   │  QtWallpaperEngine★   AutostartManager             │
   │  SystemScreenDetector                              │
   └────────────────────────────────────────────────────┘
          ★ = único adapter con PyQt6.QtCore (QObject/QProcess/Signal)
```

| Puerto | Adapter | Archivo |
|--------|---------|---------|
| `ConfigStorePort` | `JsonConfigStore` | `adapters/config_store.py` |
| `WallpaperRepositoryPort` | `WallpaperRepository` | `adapters/repository.py` |
| `WallpaperEnginePort` | `QtWallpaperEngine` | `adapters/qt_engine.py` (QtCore-only) |
| `AutostartPort` | `AutostartManager` | `adapters/autostart.py` |
| `ScreenDetectorPort` | `SystemScreenDetector` | `adapters/screen_detector.py` |

El `bootstrap.py` (composition root) instancia cada adapter y lo inyecta en `WallpaperService`, devolviendo `(service, engine)` para que la UI conecte las señales Qt del engine.

> El `README.md` del proyecto incluye el diagrama de capas completo (versión visual ampliada de esta sección).

## Layer Contracts

### `domain/entities.py`
`@dataclass Wallpaper(path: str, title: str, type: str, preview: Path | None)`

### `domain/ports.py`
Protocols: `ConfigStorePort` (load/save), `WallpaperRepositoryPort` (scan), `WallpaperEnginePort` (start/stop/is_running/set_screen), `AutostartPort` (set_screen/write), `ScreenDetectorPort` (detect_screens/select_screen)

### `application/service.py`
`WallpaperService(repository, config_store, engine, autostart, screen_detector, default_screen, log)`. State: `active_wallpaper_path`, `process_crashed`, `screen`. Methods: `scan`, `detect_screens`, `select_initial_screen`, `set_screen`, `apply`, `stop`, `restart_active`, `set_autostart`, `on_engine_crashed`, `on_engine_finished_cleanly`, `load_config`, `save_config`.

### `adapters/`
- `config_store.py` — `JsonConfigStore(config_file, log)` implements ConfigStorePort
- `repository.py` — `WallpaperRepository(workshop_dir, log)` implements WallpaperRepositoryPort
- `autostart.py` — `AutostartManager(autostart_file, assets_dir, screen, log)` implements AutostartPort
- `screen_detector.py` — `SystemScreenDetector(log)` implements ScreenDetectorPort
- `qt_engine.py` — `QtWallpaperEngine(assets_dir, screen, parent, log)` implements WallpaperEnginePort (QtCore-only)

### `bootstrap.py`
`build_application() -> (WallpaperService, QtWallpaperEngine)` — single wiring point.

### `ui/main_window.py`
Thin: maps LeftPanel/tray signals to service methods, connects engine signals, renders service state. No coordination state stored.

### `tests/`
pytest, no QApplication: config roundtrip, repository scan, autostart output, detector parsers + select_screen, service use cases with fakes.

## Edge Cases

1. **Saved screen not connected** → `select_screen` falls back to default/first detected; engine retargeted
2. **No monitors detected** → combo empty; engine keeps saved/default screen; config never clobbered (fallback in `_save_config`)
3. **Engine crash while wallpaper active** → `on_engine_crashed` sets flag; status shows "Detenido (crash)"
4. **Clean engine exit** → `on_engine_finished_cleanly` clears active path; highlight removed
5. **Monitor switch while playing** → `restart_active` relaunches on the new screen
6. **Config file corrupt/missing** → `load()` returns `{}`; app starts clean

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `domain/__init__.py`, `domain/entities.py`, `domain/ports.py` | Create | Domain layer |
| `application/__init__.py`, `application/service.py` | Create | Application layer |
| `adapters/__init__.py`, `adapters/config_store.py`, `adapters/repository.py`, `adapters/autostart.py`, `adapters/screen_detector.py`, `adapters/qt_engine.py` | Create | Adapters layer |
| `bootstrap.py` | Create | Composition root |
| `tests/` (5 files) | Create | pytest suite |
| `ui/main_window.py` | Modify | Thin UI over service |
| `ui/left_panel.py` | Modify | Import from `domain.entities`; add `get_wallpaper()` |
| `wallpaper_selector.py` | Modify | Use `bootstrap.build_application()` |
| `AGENTS.md` | Modify | Layer rules |
| `models.py`, `config_store.py`, `wallpaper_repository.py`, `autostart.py`, `wallpaper_engine.py`, `screen_detector.py` | Delete | Migrated into layers |

## Migration / Rollout

Adapters are renamed classes of the previous modules (`ConfigStore` → `JsonConfigStore`, `WallpaperEngineProcess` → `QtWallpaperEngine`, module-level screen functions → `SystemScreenDetector`). Rollback: restore the deleted root modules and previous `ui/`/entrypoint from git.

## Open Questions

None.
