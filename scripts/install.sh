#!/usr/bin/env bash
# Reproduce the Wallpaper Selector setup on another Linux machine.
# Idempotent: safe to run more than once.
set -euo pipefail

# ----------------------------------------------------------------------
# Defaults / globals
# ----------------------------------------------------------------------
ASSUME_YES=0
DRY_RUN=0
WITH_ENGINE=1
WITH_VENV=1
OPT_WORKSHOP=""
OPT_ASSETS=""
OPT_SCREEN=""

WORKSHOP_DIR=""
ASSETS_DIR=""
SCREEN_NAME=""

ENGINE_RESULT="unknown"
PATHS_ENV_LOADED_ALL=0

REPO_ROOT=""
DISTRO_FAMILY=""
SUDO=()

# ----------------------------------------------------------------------
# Output helpers
# ----------------------------------------------------------------------
info() { printf '==> %s\n' "$*"; }
warn() { printf 'AVISO: %s\n' "$*" >&2; }
die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

print_cmd() {
    local arg
    for arg in "$@"; do
        printf '%q ' "$arg"
    done
    printf '\n'
}

# Print a command in dry-run mode; otherwise run it.
run() {
    if [[ $DRY_RUN -eq 1 ]]; then
        printf '  [dry-run] '
        print_cmd "$@"
        return 0
    fi
    "$@"
}

# Print a root command in dry-run mode, mirroring run_as_root.
dry_root_cmd() {
    printf '  [dry-run] '
    if [[ ${#SUDO[@]} -gt 0 ]]; then
        print_cmd "${SUDO[@]}" "$@"
    else
        print_cmd "$@"
    fi
}

# Run as root only when the script itself is not root.
run_as_root() {
    if [[ ${#SUDO[@]} -gt 0 ]]; then
        run "${SUDO[@]}" "$@"
    else
        run "$@"
    fi
}

usage() {
    cat <<'EOF'
Uso: scripts/install.sh [opciones]

Instala las dependencias, configura las rutas de datos y deja la app lista
para lanzarse en otra máquina Linux.

Opciones:
  --yes                 No pedir confirmación (modo no interactivo).
  --dry-run             Mostrar los comandos sin ejecutar nada que mute el sistema.
  --no-engine           No instalar linux-wallpaperengine.
  --no-venv             No crear/actualizar el venv de tests.
  --workshop DIR        Ruta del contenido Workshop de Wallpaper Engine (431960).
  --assets DIR          Ruta de los assets de Wallpaper Engine.
  --screen NAME         Nombre del monitor (p. ej. DP-2).
  --help                Mostrar esta ayuda y salir.

Sin --workshop/--assets, el script detecta la biblioteca de Steam desde
libraryfolders.vdf y deriva las rutas automáticamente. No copies el Workshop
desde otra máquina: instalá Steam + Wallpaper Engine y dejá que Steam cree el
contenido.
EOF
}

# ----------------------------------------------------------------------
# Argument parsing (before any side effect)
# ----------------------------------------------------------------------
parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --yes) ASSUME_YES=1 ;;
            --dry-run) DRY_RUN=1 ;;
            --no-engine) WITH_ENGINE=0 ;;
            --no-venv) WITH_VENV=0 ;;
            --workshop)
                [[ $# -ge 2 ]] || die "Falta el valor de --workshop"
                OPT_WORKSHOP="$2"
                shift
                ;;
            --assets)
                [[ $# -ge 2 ]] || die "Falta el valor de --assets"
                OPT_ASSETS="$2"
                shift
                ;;
            --screen)
                [[ $# -ge 2 ]] || die "Falta el valor de --screen"
                OPT_SCREEN="$2"
                shift
                ;;
            --help | -h)
                usage
                exit 0
                ;;
            *)
                die "Opción desconocida: $1 (usá --help)"
                ;;
        esac
        shift
    done
}

# ----------------------------------------------------------------------
# Repo root / platform
# ----------------------------------------------------------------------
resolve_repo_root() {
    local script_dir
    script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
    REPO_ROOT="$(cd -- "$script_dir/.." && pwd)"
    cd "$REPO_ROOT"
}

setup_sudo() {
    if [[ $EUID -eq 0 ]]; then
        if [[ $DRY_RUN -eq 1 ]]; then
            warn "Ejecutando como root en dry-run; en una instalación real ejecutá el script como tu usuario normal."
            return 0
        fi
        die "No ejecutes este script como root ni con sudo. Ejecutalo como tu usuario normal; el script usará sudo cuando sea necesario."
    fi
    if command -v sudo >/dev/null 2>&1; then
        SUDO=(sudo)
    elif [[ $DRY_RUN -eq 1 ]]; then
        warn "'sudo' no está disponible; en dry-run se muestra como si existiera."
        SUDO=(sudo)
    else
        die "Se requieren permisos de root y 'sudo' no está disponible."
    fi
}

os_release_field() {
    local key="$1" line
    [[ -r /etc/os-release ]] || return 0
    line="$(grep -m1 -E "^${key}=" /etc/os-release || true)"
    [[ -n $line ]] || return 0
    line="${line#*=}"
    line="${line%\"}"
    line="${line#\"}"
    printf '%s' "$line"
}

detect_distro() {
    local id like combined
    id="$(os_release_field ID | tr '[:upper:]' '[:lower:]')"
    like="$(os_release_field ID_LIKE | tr '[:upper:]' '[:lower:]')"
    combined=" $id $like "
    case "$combined" in
        *" arch "*) printf 'arch' ;;
        *" debian "* | *" ubuntu "*) printf 'debian' ;;
        *" fedora "* | *" rhel "*) printf 'fedora' ;;
        *) printf 'unknown' ;;
    esac
}

confirm() {
    [[ $ASSUME_YES -eq 1 || $DRY_RUN -eq 1 ]] && return 0
    local answer=""
    if ! read -r -p "$1 [y/N] " answer; then
        return 1
    fi
    case "$answer" in
        [yY] | [yY][eE][sS]) return 0 ;;
        *) return 1 ;;
    esac
}

# Validate explicit flags before touching the system.
preflight() {
    if [[ -n $OPT_WORKSHOP && ! -d $OPT_WORKSHOP ]]; then
        die "La ruta --workshop no existe: $OPT_WORKSHOP"
    fi
    if [[ -n $OPT_ASSETS && ! -d $OPT_ASSETS ]]; then
        die "La ruta --assets no existe: $OPT_ASSETS"
    fi
}

# ----------------------------------------------------------------------
# Engine installation
# ----------------------------------------------------------------------
install_engine_arch() {
    if command -v linux-wallpaperengine >/dev/null 2>&1; then
        info "linux-wallpaperengine ya está instalado; se omite."
        ENGINE_RESULT="present"
        return 0
    fi

    run_as_root pacman -S --needed --noconfirm git base-devel

    local helper
    for helper in yay paru; do
        if command -v "$helper" >/dev/null 2>&1; then
            info "Instalando linux-wallpaperengine-git con $helper (AUR)."
            if run "$helper" -S --needed --noconfirm linux-wallpaperengine-git; then
                ENGINE_RESULT="installed"
                return 0
            fi
            warn "'$helper' falló; se intentará compilar el paquete AUR con makepkg."
            break
        fi
    done

    info "Compilando linux-wallpaperengine-git desde AUR con makepkg."
    local tmp
    if [[ $DRY_RUN -eq 1 ]]; then
        tmp="${TMPDIR:-/tmp}/linux-wallpaperengine-git.XXXXXX"
        printf '  [dry-run] '
        print_cmd git clone --depth 1 https://aur.archlinux.org/linux-wallpaperengine-git.git "$tmp/linux-wallpaperengine-git"
        printf '  [dry-run] (cd %q && %s)\n' "$tmp/linux-wallpaperengine-git" "makepkg -si --noconfirm"
        ENGINE_RESULT="planned"
        return 0
    fi

    tmp="$(mktemp -d)"
    if ! (
        trap 'rm -rf -- "$tmp"' EXIT
        git clone --depth 1 \
            https://aur.archlinux.org/linux-wallpaperengine-git.git \
            "$tmp/linux-wallpaperengine-git"
        (cd "$tmp/linux-wallpaperengine-git" && makepkg -si --noconfirm)
    ); then
        warn "La instalación del motor desde AUR falló; se continúa sin motor. Usá --no-engine para omitirlo o compilá linux-wallpaperengine manualmente."
        WITH_ENGINE=0
        ENGINE_RESULT="failed"
        return 0
    fi
    ENGINE_RESULT="installed"
}

write_engine_wrapper() {
    local bin_rel="" wrapper=""
    if [[ -x /opt/linux-wallpaperengine/bin/linux-wallpaperengine ]]; then
        bin_rel="./bin/linux-wallpaperengine"
    elif [[ -x /opt/linux-wallpaperengine/linux-wallpaperengine ]]; then
        bin_rel="./linux-wallpaperengine"
    else
        warn "No se encontró el binario instalado en /opt/linux-wallpaperengine."
        return 1
    fi

    wrapper="#!/bin/bash
export LD_LIBRARY_PATH=\"/opt/linux-wallpaperengine/lib:\${LD_LIBRARY_PATH:-}\"
cd /opt/linux-wallpaperengine
exec $bin_rel \"\$@\""

    printf '%s\n' "$wrapper" |
        run_as_root tee /usr/local/bin/linux-wallpaperengine >/dev/null
    run_as_root chmod +x /usr/local/bin/linux-wallpaperengine
}

build_engine_from_source() {
    info "Compilando linux-wallpaperengine desde el código fuente (best-effort)."
    local tmp
    if [[ $DRY_RUN -eq 1 ]]; then
        tmp="${TMPDIR:-/tmp}/linux-wallpaperengine-src.XXXXXX"
        printf '  [dry-run] '
        print_cmd git clone --depth 1 --recurse-submodules https://github.com/Almamu/linux-wallpaperengine "$tmp/src"
        printf '  [dry-run] '
        print_cmd cmake -S "$tmp/src" -B "$tmp/build" -DCMAKE_BUILD_TYPE=Release "-DCMAKE_INSTALL_PREFIX=/opt/linux-wallpaperengine"
        printf '  [dry-run] '
        print_cmd cmake --build "$tmp/build" -j "$(nproc)"
        dry_root_cmd cmake --install "$tmp/build" --prefix /opt/linux-wallpaperengine
        printf '  [dry-run] escribir /usr/local/bin/linux-wallpaperengine\n'
        ENGINE_RESULT="planned"
        return 0
    fi

    tmp="$(mktemp -d)"
    if ! (
        trap 'rm -rf -- "$tmp"' EXIT
        git clone --depth 1 --recurse-submodules \
            https://github.com/Almamu/linux-wallpaperengine "$tmp/src"
        cmake -S "$tmp/src" -B "$tmp/build" \
            -DCMAKE_BUILD_TYPE=Release \
            -DCMAKE_INSTALL_PREFIX=/opt/linux-wallpaperengine
        cmake --build "$tmp/build" -j "$(nproc)"
        run_as_root cmake --install "$tmp/build" --prefix /opt/linux-wallpaperengine
        write_engine_wrapper
    ); then
        warn "El build del motor falló; se continúa sin motor. Continuá con --no-engine o compilá linux-wallpaperengine manualmente."
        WITH_ENGINE=0
        ENGINE_RESULT="failed"
        return 0
    fi
    ENGINE_RESULT="installed"
}

install_engine_debian() {
    if command -v linux-wallpaperengine >/dev/null 2>&1; then
        info "linux-wallpaperengine ya está instalado; se omite."
        ENGINE_RESULT="present"
        return 0
    fi
    warn "En Debian/Ubuntu el motor se compila desde fuente (best-effort)."
    if ! run_as_root apt-get install -y \
        git build-essential cmake pkg-config \
        libgl1-mesa-dev libglu1-mesa-dev libxrandr-dev \
        libxinerama-dev libxcursor-dev libxi-dev libglew-dev \
        libsdl2-dev libdbus-1-dev liblz4-dev libfreetype-dev \
        libglut-dev zlib1g-dev libglfw3-dev \
        libpulse-dev libmpv-dev libavcodec-dev \
        libavformat-dev libavutil-dev libswscale-dev; then
        warn "No se pudieron instalar las dependencias de build del motor; se continúa sin motor. Usá --no-engine o instalalo manualmente."
        WITH_ENGINE=0
        ENGINE_RESULT="failed"
        return 0
    fi
    build_engine_from_source
}

install_engine_fedora() {
    if command -v linux-wallpaperengine >/dev/null 2>&1; then
        info "linux-wallpaperengine ya está instalado; se omite."
        ENGINE_RESULT="present"
        return 0
    fi
    warn "En Fedora el motor se compila desde fuente (best-effort)."
    if ! run_as_root dnf install -y \
        git @development-tools cmake gcc-c++ mesa-libGL-devel \
        libXrandr-devel libXinerama-devel libXcursor-devel \
        libXi-devel glew-devel \
        SDL2-devel dbus-devel lz4-devel freetype-devel \
        freeglut-devel zlib-devel glfw-devel \
        pulseaudio-libs-devel mpv-devel ffmpeg-devel; then
        warn "No se pudieron instalar las dependencias de build del motor (verificá RPM Fusion para ffmpeg/mpv); se continúa sin motor."
        WITH_ENGINE=0
        ENGINE_RESULT="failed"
        return 0
    fi
    build_engine_from_source
}

# ----------------------------------------------------------------------
# System dependencies
# ----------------------------------------------------------------------
install_deps() {
    if [[ $WITH_ENGINE -eq 0 ]]; then
        ENGINE_RESULT="omitted"
    fi
    case "$DISTRO_FAMILY" in
        arch)
            info "Instalando dependencias del sistema (Arch)."
            run_as_root pacman -S --needed --noconfirm \
                python python-pyqt6 kscreen xorg-xrandr
            if [[ $WITH_ENGINE -eq 1 ]]; then
                install_engine_arch
            fi
            ;;
        debian)
            info "Instalando dependencias del sistema (Debian/Ubuntu)."
            run_as_root apt-get update
            run_as_root apt-get install -y \
                python3 python3-pyqt6 python3-venv kscreen x11-xserver-utils
            if [[ $WITH_ENGINE -eq 1 ]]; then
                install_engine_debian
            fi
            ;;
        fedora)
            info "Instalando dependencias del sistema (Fedora)."
            run_as_root dnf install -y \
                python3 python3-pyqt6 kscreen xrandr
            if [[ $WITH_ENGINE -eq 1 ]]; then
                install_engine_fedora
            fi
            ;;
        *)
            warn "Distribución no reconocida (ID/ID_LIKE fuera de arch/debian/fedora)."
            cat >&2 <<'EOF'
Instalá manualmente las dependencias:
  - Python 3.11+ y PyQt6 (python-pyqt6 en Arch, python3-pyqt6 en Debian/Fedora)
  - linux-wallpaperengine (AUR, build desde fuente o paquete del distro)
  - kscreen-doctor o xrandr para detectar monitores
  - git, cmake, g++ y librerías de desarrollo si compilás el motor
La configuración de rutas, el venv de tests y el lanzador se generan igual.
EOF
            if [[ $WITH_ENGINE -eq 1 ]]; then
                warn "El motor no se puede instalar automáticamente en esta distribución; se omite."
                WITH_ENGINE=0
                ENGINE_RESULT="unsupported"
            else
                ENGINE_RESULT="omitted"
            fi
            ;;
    esac
}

# ----------------------------------------------------------------------
# Data paths (Steam library discovery)
# ----------------------------------------------------------------------
steam_vdf_candidates() {
    printf '%s\n' \
        "$HOME/.steam/steam/steamapps/libraryfolders.vdf" \
        "$HOME/.local/share/Steam/steamapps/libraryfolders.vdf" \
        "$HOME/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps/libraryfolders.vdf"
}

extract_library_paths() {
    local vdf="$1"
    [[ -r $vdf ]] || return 0
    sed -n 's/^[[:space:]]*"path"[[:space:]]*"\([^"]*\)".*/\1/p' "$vdf"
}

collect_libraries() {
    local vdf path
    while IFS= read -r vdf; do
        [[ -n $vdf ]] || continue
        while IFS= read -r path; do
            [[ -n $path ]] || continue
            printf '%s\n' "$path"
        done < <(extract_library_paths "$vdf")
    done < <(steam_vdf_candidates)
}

choose_library() {
    local -a libs=()
    local line candidate
    while IFS= read -r line; do
        [[ -n $line ]] || continue
        libs+=("$line")
    done < <(collect_libraries | awk '!seen[$0]++')

    [[ ${#libs[@]} -gt 0 ]] || return 1

    for candidate in "${libs[@]}"; do
        if [[ -d "$candidate/steamapps/common/wallpaper_engine" ]]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    for candidate in "${libs[@]}"; do
        if [[ -d "$candidate/steamapps" ]]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    printf '%s\n' "${libs[0]}"
}

default_steam_library() {
    local steamapps
    for steamapps in \
        "$HOME/.local/share/Steam/steamapps" \
        "$HOME/.steam/steam/steamapps" \
        "$HOME/.var/app/com.valvesoftware.Steam/.local/share/Steam/steamapps"; do
        if [[ -d $steamapps ]]; then
            dirname -- "$steamapps"
            return 0
        fi
    done
    return 1
}

trim() {
    local value="$1"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    printf '%s' "$value"
}

strip_matching_quotes() {
    local value="$1"
    if [[ $value == \"*\" && ${#value} -ge 2 ]]; then
        value="${value#\"}"
        value="${value%\"}"
    elif [[ $value == \'*\' && ${#value} -ge 2 ]]; then
        value="${value#\'}"
        value="${value%\'}"
    fi
    printf '%s' "$value"
}

# Load existing paths.env as base so partial flags only override their field.
load_existing_paths_env() {
    local base_dir paths_file line key value
    local loaded_workshop="" loaded_assets="" loaded_screen=""

    base_dir="${XDG_CONFIG_HOME:-$HOME/.config}/wallpaper-selector"
    paths_file="$base_dir/paths.env"
    if [[ ! -f $paths_file || ! -r $paths_file ]]; then
        return 0
    fi

    while IFS= read -r line || [[ -n $line ]]; do
        line="$(trim "$line")"
        if [[ -z $line || $line == \#* || $line != *=* ]]; then
            continue
        fi
        key="$(trim "${line%%=*}")"
        value="$(strip_matching_quotes "$(trim "${line#*=}")")"
        if [[ -z $value ]]; then
            continue
        fi
        case "$key" in
            WALLPAPER_WORKSHOP_DIR) loaded_workshop="$value" ;;
            WALLPAPER_ASSETS_DIR) loaded_assets="$value" ;;
            WALLPAPER_SCREEN) loaded_screen="$value" ;;
        esac
    done <"$paths_file"

    if [[ -z $loaded_workshop && -z $loaded_assets && -z $loaded_screen ]]; then
        return 0
    fi

    if [[ -n $loaded_workshop ]]; then
        WORKSHOP_DIR="$loaded_workshop"
    fi
    if [[ -n $loaded_assets ]]; then
        ASSETS_DIR="$loaded_assets"
    fi
    if [[ -n $loaded_screen ]]; then
        SCREEN_NAME="$loaded_screen"
    fi
    if [[ -z $OPT_WORKSHOP && -z $OPT_ASSETS && -z $OPT_SCREEN ]]; then
        if [[ -n $loaded_workshop && -n $loaded_assets && -n $loaded_screen ]]; then
            PATHS_ENV_LOADED_ALL=1
        fi
        info "Se conservan las rutas de $paths_file (usá --workshop/--assets/--screen para sobrescribir)."
    else
        info "Se usan los valores existentes de $paths_file como base para las opciones no especificadas."
    fi
}

resolve_paths() {
    local library=""

    load_existing_paths_env

    if [[ -n $OPT_WORKSHOP ]]; then
        [[ -d $OPT_WORKSHOP ]] || die "La ruta --workshop no existe: $OPT_WORKSHOP"
        WORKSHOP_DIR="$OPT_WORKSHOP"
    fi
    if [[ -n $OPT_ASSETS ]]; then
        [[ -d $OPT_ASSETS ]] || die "La ruta --assets no existe: $OPT_ASSETS"
        ASSETS_DIR="$OPT_ASSETS"
    fi

    # Derive the missing half when only one explicit path was given.
    if [[ -z $WORKSHOP_DIR && -n $ASSETS_DIR && $ASSETS_DIR == */steamapps/common/wallpaper_engine/assets ]]; then
        WORKSHOP_DIR="${ASSETS_DIR%/steamapps/common/wallpaper_engine/assets}/steamapps/workshop/content/431960"
    fi
    if [[ -z $ASSETS_DIR && -n $WORKSHOP_DIR && $WORKSHOP_DIR == */steamapps/workshop/content/431960 ]]; then
        ASSETS_DIR="${WORKSHOP_DIR%/steamapps/workshop/content/431960}/steamapps/common/wallpaper_engine/assets"
    fi

    if [[ -z $WORKSHOP_DIR || -z $ASSETS_DIR ]]; then
        if library="$(choose_library)"; then
            info "Biblioteca de Steam detectada: $library"
        elif library="$(default_steam_library)"; then
            warn "No se encontró libraryfolders.vdf; se usa la instalación por defecto de Steam: $library"
            warn "Steam creará el contenido del Workshop cuando descargues wallpapers."
        elif [[ $DRY_RUN -eq 1 ]]; then
            warn "No se encontró ninguna biblioteca de Steam (continuando en dry-run)."
            library=""
        else
            library=""
        fi

        if [[ -n $library ]]; then
            if [[ -z $WORKSHOP_DIR ]]; then
                WORKSHOP_DIR="$library/steamapps/workshop/content/431960"
            fi
            if [[ -z $ASSETS_DIR ]]; then
                ASSETS_DIR="$library/steamapps/common/wallpaper_engine/assets"
            fi
        fi
    fi

    if [[ $DRY_RUN -eq 1 ]]; then
        if [[ -z $WORKSHOP_DIR ]]; then
            WORKSHOP_DIR="/RUTA/DE/STEAM/steamapps/workshop/content/431960"
        fi
        if [[ -z $ASSETS_DIR ]]; then
            ASSETS_DIR="/RUTA/DE/STEAM/steamapps/common/wallpaper_engine/assets"
        fi
    fi

    if [[ -z $WORKSHOP_DIR ]]; then
        if [[ -n $OPT_ASSETS ]]; then
            die "No se pudo derivar la ruta de Workshop desde --assets. Pasá también --workshop."
        fi
        die "No se encontró la ruta de Workshop. Pasá --workshop, o instalá Steam + Wallpaper Engine primero."
    fi
    if [[ -z $ASSETS_DIR ]]; then
        if [[ -n $OPT_WORKSHOP ]]; then
            die "No se pudo derivar la ruta de assets desde --workshop. Pasá también --assets."
        fi
        die "No se encontró la ruta de assets. Pasá --assets, o instalá Wallpaper Engine desde Steam."
    fi

    if [[ ! -d $WORKSHOP_DIR ]]; then
        warn "El contenido de Workshop no existe todavía: $WORKSHOP_DIR"
        warn "Steam lo creará cuando instales Wallpaper Engine y descargues wallpapers."
        warn "Se guardará igual la ruta para que la app funcione cuando aparezca."
    fi
    if [[ ! -d $ASSETS_DIR ]]; then
        warn "No se encontraron los assets del motor todavía: $ASSETS_DIR"
        warn "Instalá Wallpaper Engine desde Steam para poblarlos; la ruta queda configurada."
    fi
}

# ----------------------------------------------------------------------
# Screen resolution
# ----------------------------------------------------------------------
resolve_screen() {
    if [[ -n $OPT_SCREEN ]]; then
        SCREEN_NAME="$OPT_SCREEN"
        return 0
    fi
    if [[ -n $SCREEN_NAME ]]; then
        info "Se conserva el monitor configurado: $SCREEN_NAME"
        return 0
    fi

    local detected=""
    detected="$(python3 -c 'from adapters.screen_detector import SystemScreenDetector
s = SystemScreenDetector().detect_screens()
print(s[0] if s else "")' 2>/dev/null || true)"

    if [[ -z $detected ]] && command -v xrandr >/dev/null 2>&1; then
        detected="$(xrandr --query 2>/dev/null | awk '$2 == "connected" { print $1; exit }' || true)"
    fi

    if [[ -n $detected ]]; then
        SCREEN_NAME="$detected"
        info "Monitor detectado: $SCREEN_NAME"
    else
        SCREEN_NAME="DP-2"
        warn "No se detectó ningún monitor; se usa '$SCREEN_NAME' por defecto."
    fi
}

# ----------------------------------------------------------------------
# Config, venv, launcher, verification
# ----------------------------------------------------------------------
write_paths_env() {
    local base_dir paths_file
    base_dir="${XDG_CONFIG_HOME:-$HOME/.config}/wallpaper-selector"
    paths_file="$base_dir/paths.env"

    if [[ $PATHS_ENV_LOADED_ALL -eq 1 ]]; then
        info "paths.env existente conservado: $paths_file"
        info "  WALLPAPER_WORKSHOP_DIR = $WORKSHOP_DIR"
        info "  WALLPAPER_ASSETS_DIR   = $ASSETS_DIR"
        info "  WALLPAPER_SCREEN       = $SCREEN_NAME"
        return 0
    fi

    if [[ $DRY_RUN -eq 1 ]]; then
        printf '  [dry-run] mkdir -p %q\n' "$base_dir"
        printf '  [dry-run] escribir %q con el contenido simulado:\n' "$paths_file"
        printf '    WALLPAPER_WORKSHOP_DIR="%s"\n' "$WORKSHOP_DIR"
        printf '    WALLPAPER_ASSETS_DIR="%s"\n' "$ASSETS_DIR"
        printf '    WALLPAPER_SCREEN="%s"\n' "$SCREEN_NAME"
        return 0
    fi

    mkdir -p "$base_dir"
    {
        printf 'WALLPAPER_WORKSHOP_DIR="%s"\n' "$WORKSHOP_DIR"
        printf 'WALLPAPER_ASSETS_DIR="%s"\n' "$ASSETS_DIR"
        printf 'WALLPAPER_SCREEN="%s"\n' "$SCREEN_NAME"
    } >"$paths_file"

    info "paths.env escrito: $paths_file"
    cat "$paths_file"

    if [[ -f "$base_dir/config.json" ]]; then
        info "config.json existente preservado: $base_dir/config.json"
    fi
}

setup_venv() {
    [[ $WITH_VENV -eq 1 ]] || {
        info "Se omite el venv (--no-venv)."
        return 0
    }
    info "Preparando el venv de tests."
    if [[ ! -d "$REPO_ROOT/.venv" ]]; then
        run python3 -m venv "$REPO_ROOT/.venv"
    fi
    run "$REPO_ROOT/.venv/bin/pip" install --upgrade pip
    run "$REPO_ROOT/.venv/bin/pip" install -r "$REPO_ROOT/requirements-dev.txt"
}

install_launcher() {
    local data_home apps_dir desktop_file
    data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
    apps_dir="$data_home/applications"
    desktop_file="$apps_dir/wallpaper-selector.desktop"

    info "Instalando lanzador: $desktop_file"
    if [[ $DRY_RUN -eq 1 ]]; then
        printf '  [dry-run] mkdir -p %q\n' "$apps_dir"
        printf '  [dry-run] escribir %q\n' "$desktop_file"
        return 0
    fi

    mkdir -p "$apps_dir"
    cat >"$desktop_file" <<EOF
[Desktop Entry]
Type=Application
Name=Wallpaper Selector
Comment=Selecciona y aplica wallpapers de Wallpaper Engine
Exec=python3 "$REPO_ROOT/wallpaper_selector.py"
Path=$REPO_ROOT
Icon=preferences-desktop-wallpaper
Terminal=false
Categories=Utility;
EOF

    if command -v desktop-file-validate >/dev/null 2>&1; then
        desktop-file-validate "$desktop_file" || warn "desktop-file-validate reportó problemas."
    fi
}

verify_install() {
    info "Verificando la instalación."
    if [[ $WITH_VENV -eq 1 ]]; then
        run "$REPO_ROOT/.venv/bin/python" -m pytest -q
    fi
    run python3 -c 'import PyQt6'
    run python3 -c 'import config; print(config.WORKSHOP_DIR, config.ASSETS_DIR, config.SCREEN)'
}

print_summary() {
    local base_dir autostart_dir banner engine_status venv_status paths_label
    base_dir="${XDG_CONFIG_HOME:-$HOME/.config}/wallpaper-selector"
    autostart_dir="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"

    case "$ENGINE_RESULT" in
        present)
            if [[ $DRY_RUN -eq 1 ]]; then
                engine_status="ya presente (se omitiría)"
            else
                engine_status="ya presente (linux-wallpaperengine)"
            fi
            ;;
        installed) engine_status="instalado (linux-wallpaperengine)" ;;
        planned) engine_status="se instalaría (linux-wallpaperengine)" ;;
        omitted) engine_status="omitido (--no-engine)" ;;
        unsupported) engine_status="no instalado (distribución no soportada)" ;;
        failed) engine_status="FALLÓ (usá --no-engine o compilá manualmente; revisá los mensajes)" ;;
        *)
            if [[ $WITH_ENGINE -eq 0 ]]; then
                engine_status="omitido"
            else
                engine_status="desconocido"
            fi
            ;;
    esac

    if [[ $WITH_VENV -eq 0 ]]; then
        venv_status="omitido (--no-venv)"
    elif [[ $DRY_RUN -eq 1 ]]; then
        venv_status="se recrearía/actualizaría en $REPO_ROOT/.venv"
    else
        venv_status="$REPO_ROOT/.venv"
    fi

    if [[ $DRY_RUN -eq 1 ]]; then
        banner="SIMULACIÓN (--dry-run): no se modificó nada"
        paths_label="Rutas que se escribirían en"
    else
        banner="Instalación finalizada"
        paths_label="Rutas configuradas en"
    fi

    cat <<EOF

==============================================================
 $banner
==============================================================
 Modo:              $([[ $DRY_RUN -eq 1 ]] && echo "simulación (--dry-run)" || echo "instalación real")
 Distro:            $DISTRO_FAMILY
 Motor:             $engine_status
 Venv de tests:     $venv_status

 $paths_label $base_dir/paths.env:
   WALLPAPER_WORKSHOP_DIR = $WORKSHOP_DIR
   WALLPAPER_ASSETS_DIR   = $ASSETS_DIR
   WALLPAPER_SCREEN       = $SCREEN_NAME

 Cómo lanzar la app:
   python3 $REPO_ROOT/wallpaper_selector.py
   (o desde el menú de aplicaciones: "Wallpaper Selector")

 Nota: la app regenera su entrada de autostart del motor desde la UI;
 no hace falta editar $autostart_dir a mano.
==============================================================
EOF
}

# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
main() {
    parse_args "$@"
    resolve_repo_root
    setup_sudo
    DISTRO_FAMILY="$(detect_distro)"
    info "Distribución detectada: $DISTRO_FAMILY"

    if ! confirm "Se instalarán paquetes del sistema y se configurará la app. ¿Continuar?"; then
        info "Cancelado por el usuario."
        exit 0
    fi

    preflight
    resolve_paths
    install_deps
    resolve_screen
    write_paths_env
    setup_venv
    install_launcher
    verify_install
    print_summary
}

main "$@"
