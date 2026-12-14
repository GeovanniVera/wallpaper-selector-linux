# Wallpaper Selector

Selecciona y aplica wallpapers de Wallpaper Engine en Linux (via `linux-wallpaperengine`).

## Arquitectura Hexagonal (Ports & Adapters)

El proyecto sigue una arquitectura hexagonal con dependencias estrictas hacia adentro:
`ui/ → application/ + adapters/ → domain/`. La lógica de negocio vive en el centro sin
depender de Qt, y cada puerto es implementado por un adapter concreto que inyecta
`bootstrap.py` (composition root).

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        FRAMEWORK (UI) — Qt widgets                       │
│                                                                          │
│   wallpaper_selector.py (entrypoint)                                     │
│     │                                                                   │
│     ├─► bootstrap.py (composition root — DI)                             │
│     │    build_application() → (service, engine)                         │
│     │                                                                   │
│     └─► ui/main_window.py  ← construida por el entrypoint con            │
│           (service, engine) devueltos por bootstrap; mapea señales      │
│           ├─ ui/left_panel.py    ├─ ui/right_panel.py                   │
│           └─ ui/tray.py                                                │
└───────────────┬──────────────────────────────────────────────────────────┘
                │  (depende solo de Protocols + QtWallpaperEngine)
┌───────────────▼──────────────────────────────────────────────────────────┐
│                        APPLICATION — service.py                           │
│                                                                          │
│   WallpaperService (application/service.py)                              │
│   • estado: active_wallpaper_path, process_crashed, screen               │
│   • casos de uso: apply, stop, restart_active, set_screen, set_autostart,│
│     scan, detect_screens, save_config…                                  │
└───────┬───────────────┬───────────────┬───────────────┬──────────────────┘
        │  inyecta      │               │               │
        │               │               │               │
┌───────▼──────┐ ┌──────▼───────┐ ┌─────▼──────┐ ┌─────▼──────┐
│  PUERTOS     │ │  PUERTOS     │ │  PUERTOS   │ │  PUERTOS   │
│ (Protocols)  │ │ (Protocols)  │ │ (Protocols)│ │ (Protocols)│
└───────┬──────┘ └──────┬───────┘ └─────┬──────┘ └─────┬──────┘
        │               │               │               │
        ▼               ▼               ▼               ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                        ADAPTERS (infraestructura)                        │
│                                                                          │
│   ConfigStorePort  →  adapters/config_store.py    (JsonConfigStore)      │
│   WallpaperRepositoryPort → adapters/repository.py (WallpaperRepository) │
│   WallpaperEnginePort → adapters/qt_engine.py     (QtWallpaperEngine) ★  │
│   AutostartPort     →  adapters/autostart.py      (AutostartManager)     │
│   ScreenDetectorPort→  adapters/screen_detector.py (SystemScreenDetector)│
│                                                                          │
│   ★ único adapter que usa PyQt6.QtCore (QObject/QProcess/Signal).        │
│     Ningún adapter importa PyQt6.QtWidgets.                              │
└──────────────────────────────────────────────────────────────────────────┘
        │                               │
        ▼                               ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                         DOMAIN — cero dependencias                       │
│                                                                          │
│   domain/entities.py  →  Wallpaper (dataclass)                           │
│   domain/ports.py     →  Protocolos (contratos)                          │
└──────────────────────────────────────────────────────────────────────────┘
```

### Mapeo Puerto → Adapter

| Puerto (`domain/ports.py`) | Adapter | Responsabilidad |
|---|---|---|
| `ConfigStorePort` | `JsonConfigStore` (`adapters/config_store.py`) | Persistir config en `config.json` |
| `WallpaperRepositoryPort` | `WallpaperRepository` (`adapters/repository.py`) | Escanear el directorio de Workshop |
| `WallpaperEnginePort` | `QtWallpaperEngine` (`adapters/qt_engine.py`) | Lanzar/detener `linux-wallpaperengine` (QtCore) |
| `AutostartPort` | `AutostartManager` (`adapters/autostart.py`) | Generar el `.desktop` de autostart |
| `ScreenDetectorPort` | `SystemScreenDetector` (`adapters/screen_detector.py`) | Detectar monitores (wlr-randr/kscreen-doctor/xrandr) |

### Reglas de capas

- **`domain/`** — sin `PyQt6`. Entidades + puertos.
- **`application/`** — sin `PyQt6`. Orquesta casos de uso vía puertos.
- **`adapters/`** — implementa los puertos; solo `qt_engine.py` usa `QtCore`.
- **`ui/`** — única capa que importa `PyQt6.QtWidgets`.
- **`bootstrap.py`** — composition root; único lugar donde se instancian adapters.

## Uso

```bash
# Lanzar la app (usa PyQt6 del sistema)
python3 wallpaper_selector.py

# Tests (venv local solo para pytest; PyQt6 viene del sistema)
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

> El `.venv/` se recrea en cada máquina, nunca se copia entre equipos: contiene
> rutas absolutas al intérprete y binarios del sistema.

La carpeta de configuración respeta `$XDG_CONFIG_HOME` (si no está definida,
usa `~/.config`). El `wallpaper-selector.desktop` que vive en el repo es un
**ejemplo** con una ruta absoluta fija: `scripts/install.sh` genera el lanzador
real en `$XDG_DATA_HOME/applications`.

## Instalación automatizada en otra máquina

`scripts/install.sh` reproduce la instalación completa de forma idempotente
(dependencias del sistema, motor, configuración de rutas, venv de tests y
lanzador de escritorio).

```bash
# Ver qué haría, sin mutar nada
scripts/install.sh --dry-run --yes

# Instalación no interactiva típica
scripts/install.sh --yes

# Omitir el motor o el venv si ya están resueltos
scripts/install.sh --no-engine --no-venv

# Forzar rutas o monitor concretos
scripts/install.sh --workshop "/ruta/steamapps/workshop/content/431960" \
                   --assets "/ruta/steamapps/common/wallpaper_engine/assets" \
                   --screen DP-2
```

- En Arch y derivados instala `linux-wallpaperengine-git` desde AUR (con `yay`,
  `paru` o `makepkg`). En Debian/Fedora compila el motor desde el código fuente
  de `linux-wallpaperengine` de forma *best-effort*; revisá los mensajes por si
  faltan dependencias de desarrollo.
- **No copies el Workshop de 3.9 GB**: instalá Steam + Wallpaper Engine en la
  máquina nueva y dejá que Steam descargue el contenido. El script detecta la
  biblioteca desde `libraryfolders.vdf` y deriva las rutas; si el contenido
  todavía no existe, avisa y guarda la ruta para cuando Steam lo cree.
- Las rutas quedan en `${XDG_CONFIG_HOME:-~/.config}/wallpaper-selector/paths.env`
  y sobrescriben `WORKSHOP_DIR`, `ASSETS_DIR` y `SCREEN` sin editar código:

  ```ini
  WALLPAPER_WORKSHOP_DIR="/ruta/steamapps/workshop/content/431960"
  WALLPAPER_ASSETS_DIR="/ruta/steamapps/common/wallpaper_engine/assets"
  WALLPAPER_SCREEN="DP-2"
  ```

  Si una variable ya está exportada en el entorno, el archivo no la pisa.
  El `config.json` existente se preserva.
- El `.venv/` se recrea con `python3 -m venv` y `requirements-dev.txt`; nunca
  lo copies de otra máquina.

