# Migrar Wallpaper Selector a otra máquina Linux

Guía para reproducir la app en un host nuevo **sin copiar** el `.venv`, el
contenido del Workshop ni los archivos generados de `~/.config`.

## Qué NO se migra

| Cosa | Por qué | Qué hacer |
|---|---|---|
| `.venv/` | Binarios atados al Python y al host | El instalador lo recrea |
| Workshop (`431960`, ~3.9 GB) | Se descarga con Steam | Instalá Steam + Wallpaper Engine y bajá los wallpapers |
| `~/.config/wallpaper-selector/config.json` | Guarda rutas y monitor viejos | Se regenera; el instalador deja `paths.env` |
| `~/.config/autostart/wallpaper-engine.desktop` | Tiene rutas y monitor hardcodeados | La app lo regenera desde la UI |
| `/usr/bin/linux-wallpaperengine` y `/opt/linux-wallpaperengine` | Son del paquete, no del proyecto | Se reinstalan (AUR o build desde fuente) |

## Qué SÍ se migra

El repositorio del proyecto (`wallpaper_selector.py`, `adapters/`, `application/`,
`domain/`, `ui/`, `config.py`, `scripts/`, `tests/`). Nada más.

## Requisitos

- Python 3.11+ con **PyQt6** instalado a nivel sistema (`python-pyqt6` en Arch,
  `python3-pyqt6` en Debian/Ubuntu y Fedora).
- `linux-wallpaperengine`. En Arch-family: paquete AUR `linux-wallpaperengine-git`.
  En Debian/Fedora el instalador intenta compilarlo desde fuente (best-effort).
- `kscreen-doctor` (paquete `kscreen`) o `xrandr` para detectar el monitor.
- Steam con Wallpaper Engine instalado, y al menos un wallpaper suscrito.

## Instalación automatizada

```bash
# 1) Clonar/copiar el repo en la máquina nueva
git clone <tu-repo> ~/Developer/personal/wallpaper-selector
cd ~/Developer/personal/wallpaper-selector

# 2) Simular primero (no toca nada)
bash scripts/install.sh --dry-run --yes

# 3) Instalar de verdad
bash scripts/install.sh --yes

# 4) Lanzar (o desde el menú de aplicaciones: "Wallpaper Selector")
python3 wallpaper_selector.py
```

El script es idempotente: podés correrlo las veces que necesites.

### Qué hace `scripts/install.sh`

1. Detecta la distro por `/etc/os-release` (`arch`, `debian`, `fedora`).
2. Resuelve las rutas de Steam **antes** de instalar paquetes (falla rápido si no
   hay datos en vez de instalar cientos de MB para nada).
3. Instala dependencias:
   - **Arch/CachyOS:** `python`, `python-pyqt6`, `kscreen`, `xorg-xrandr`,
     `git`, `base-devel` y el motor desde AUR (`yay` → `paru` → `makepkg`).
   - **Debian/Ubuntu y Fedora:** paquetes base + dependencias de build y compila
     el motor desde `Almamu/linux-wallpaperengine` en `/opt/linux-wallpaperengine`
     con wrapper en `/usr/local/bin` (best-effort).
4. Detecta el monitor real y escribe
   `${XDG_CONFIG_HOME:-~/.config}/wallpaper-selector/paths.env`.
5. Recrea `.venv` e instala `requirements-dev.txt` (solo pytest; PyQt6 es del sistema).
6. Instala el lanzador en
   `${XDG_DATA_HOME:-~/.local/share}/applications/wallpaper-selector.desktop`.
7. Corre los tests y verifica que `config` resuelva las rutas.

### Opciones

```text
--yes                 No pedir confirmación
--dry-run             Mostrar qué haría sin mutar el sistema
--no-engine           No instalar linux-wallpaperengine
--no-venv             No crear/actualizar el venv de tests
--workshop DIR        Forzar la ruta del Workshop (…/431960)
--assets DIR          Forzar la ruta de assets de Wallpaper Engine
--screen NAME         Forzar el monitor (p. ej. DP-1, HDMI-A-1)
--help                Ayuda
```

Sin `--workshop`/`--assets`, las rutas se descubren leyendo
`libraryfolders.vdf` y las ubicaciones por defecto de Steam
(`~/.local/share/Steam`, `~/.steam/steam`, Flatpak). Si el Workshop todavía no
existe, avisa y deja la ruta configurada igual: Steam la crea al descargar.

## Configuración de rutas sin tocar código

`config.py` resuelve, en este orden:

1. Variable de entorno (`WALLPAPER_WORKSHOP_DIR`, `WALLPAPER_ASSETS_DIR`,
   `WALLPAPER_SCREEN`).
2. `~/.config/wallpaper-selector/paths.env`.
3. Descubrimiento automático de la librería de Steam.

Ejemplo de `paths.env`:

```bash
WALLPAPER_WORKSHOP_DIR="/home/usuario/.local/share/Steam/steamapps/workshop/content/431960"
WALLPAPER_ASSETS_DIR="/home/usuario/.local/share/Steam/steamapps/common/wallpaper_engine/assets"
WALLPAPER_SCREEN="DP-1"
```

Para saber el nombre exacto del monitor en la máquina nueva:

```bash
kscreen-doctor -o    # KDE Plasma
xrandr --query       # X11 / XWayland
```

## Si llevás el disco externo con los datos

Podés mover el disco y montarlo en la misma ruta (`/mnt/wd2tb`), o montarlo en
otra ruta y pasarla explícita:

```bash
bash scripts/install.sh --yes \
  --workshop /mnt/wd2tb/SteamLibrary/steamapps/workshop/content/431960 \
  --assets /mnt/wd2tb/SteamLibrary/steamapps/common/wallpaper_engine/assets \
  --screen DP-1
```

Registrá la carpeta como librería en Steam (`libraryfolders.vdf`) para que Steam
siga actualizando los workshop items.

## Verificación

```bash
cd ~/Developer/personal/wallpaper-selector

# Tests
.venv/bin/python -m pytest -q          # esperado: 44 passed

# Rutas resueltas
python3 -c "import config; print(config.WORKSHOP_DIR, config.ASSETS_DIR, config.SCREEN)"

# Motor disponible
which linux-wallpaperengine

# App
python3 wallpaper_selector.py
```

Después probá desde la UI: aplicar un wallpaper, audio on/off, detener y
reiniciar, y configurar el autostart.

## Problemas frecuentes

| Síntoma | Causa / solución |
|---|---|
| `No existe la carpeta: …/431960` | Steam no descargó wallpapers todavía, o la ruta no es la correcta. Verificá `paths.env`. |
| El wallpaper no aparece en el monitor | `WALLPAPER_SCREEN` no coincide. Corré `kscreen-doctor -o` y pasá `--screen`. |
| `ModuleNotFoundError: PyQt6` | Falta `python-pyqt6` / `python3-pyqt6`; el venv no lo provee. |
| `linux-wallpaperengine: not found` | Instalá el paquete AUR, o corré el instalador sin `--no-engine`. |
| `El build del motor falló` | Debian/Fedora: revisá las deps de desarrollo o instalá el motor manualmente; la app queda configurada igual. |
| Autostart no arranca el wallpaper | Regeneralo desde la UI (escribe el `.desktop` con las rutas actuales). |

## Notas

- El `wallpaper-selector.desktop` que está en el repo es una **plantilla** con
  ruta absoluta; el instalador genera la entrada real en
  `~/.local/share/applications/`.
- `.venv` está en `.gitignore`: nunca lo copies entre máquinas.
- Los builds de motor en Debian/Fedora son best-effort; los nombres de paquetes
  cambian entre versiones (`freeglut3-dev` vs `libglut-dev`, RPM Fusion para
  ffmpeg).
