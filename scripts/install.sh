#!/usr/bin/env bash
# Install Wispr Local on Linux (user-local install, distro-friendly)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WISPR_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
APP_NAME="Wispr"

NON_INTERACTIVE=0
AUTOSTART_MODE="ask" # ask|yes|no
SKIP_SYSTEM_DEPS=0

usage() {
  cat <<EOF
Usage: ./install.sh [options]

Options:
  -y, --yes              Non-interactive mode (best-effort defaults)
      --autostart        Enable autostart
      --no-autostart     Disable autostart
      --skip-system-deps Skip package manager dependency install attempt
  -h, --help             Show this help
EOF
}

log() { printf '\033[1;34m[wispr]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[warn]\033[0m %s\n' "$*"; }
err() { printf '\033[1;31m[error]\033[0m %s\n' "$*"; }

for arg in "$@"; do
  case "$arg" in
    -y|--yes) NON_INTERACTIVE=1 ;;
    --autostart) AUTOSTART_MODE="yes" ;;
    --no-autostart) AUTOSTART_MODE="no" ;;
    --skip-system-deps) SKIP_SYSTEM_DEPS=1 ;;
    -h|--help) usage; exit 0 ;;
    *) err "Unknown option: $arg"; usage; exit 1 ;;
  esac
done

session_type() {
  if [ "${XDG_SESSION_TYPE:-}" = "wayland" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; then
    echo "wayland"
  else
    echo "x11"
  fi
}

detect_pkg_manager() {
  if command -v pacman >/dev/null 2>&1; then
    echo pacman
  elif command -v apt-get >/dev/null 2>&1; then
    echo apt
  elif command -v dnf >/dev/null 2>&1; then
    echo dnf
  elif command -v zypper >/dev/null 2>&1; then
    echo zypper
  else
    echo unknown
  fi
}

have_sudo() {
  command -v sudo >/dev/null 2>&1
}

run_privileged() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  elif have_sudo; then
    sudo "$@"
  else
    return 1
  fi
}

install_system_packages() {
  local pm="$1"
  local sess="$2"

  log "Attempting to install system dependencies via: $pm"

  case "$pm" in
    pacman)
      run_privileged pacman -Sy --needed --noconfirm \
        python python-pip python-virtualenv python-gobject gtk4 gtk3 \
        libayatana-appindicator xdotool xclip xsel wl-clipboard || return 1
      ;;
    apt)
      run_privileged apt-get update || return 1
      run_privileged apt-get install -y \
        python3 python3-pip python3-venv python3-gi \
        gir1.2-gtk-4.0 gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 \
        xdotool xclip xsel wl-clipboard || return 1
      ;;
    dnf)
      run_privileged dnf install -y \
        python3 python3-pip python3-gobject gtk4 gtk3 \
        libayatana-appindicator xdotool xclip xsel wl-clipboard || return 1
      ;;
    zypper)
      run_privileged zypper --non-interactive install \
        python3 python3-pip python3-virtualenv python3-gobject \
        gtk4-tools gtk3-tools libayatana-appindicator3-1 \
        xdotool xclip xsel wl-clipboard || return 1
      ;;
    *)
      return 1
      ;;
  esac

  if [ "$sess" = "wayland" ]; then
    warn "Wayland session detected: install 'wtype' manually if you want synthetic typing support."
  fi
}

check_python_and_gi() {
  command -v python3 >/dev/null 2>&1 || return 1
  python3 - <<'PY' >/dev/null 2>&1
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk", "3.0")
try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
except Exception:
    pass
from gi.repository import Gtk
PY
}

show_manual_deps_help() {
  cat <<'EOF'
Please install dependencies manually, then re-run install.sh:

Arch:
  sudo pacman -S python python-pip python-virtualenv python-gobject gtk4 gtk3 \
       libayatana-appindicator xdotool xclip xsel wl-clipboard

Ubuntu/Debian:
  sudo apt install python3 python3-pip python3-venv python3-gi \
       gir1.2-gtk-4.0 gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 \
       xdotool xclip xsel wl-clipboard

Fedora:
  sudo dnf install python3 python3-pip python3-gobject gtk4 gtk3 \
       libayatana-appindicator xdotool xclip xsel wl-clipboard

openSUSE:
  sudo zypper install python3 python3-pip python3-virtualenv python3-gobject \
       gtk4-tools gtk3-tools libayatana-appindicator3-1 xdotool xclip xsel wl-clipboard

Note: On Wayland, install 'wtype' for synthetic typing support.
EOF
}

should_enable_autostart() {
  case "$AUTOSTART_MODE" in
    yes) return 0 ;;
    no) return 1 ;;
  esac

  if [ "$NON_INTERACTIVE" -eq 1 ]; then
    return 1
  fi

  read -r -p "Enable autostart on login? [y/N] " reply
  [[ "$reply" =~ ^[Yy]$ ]]
}

install_icons() {
  log "Installing icons..."
  local icon_root="$HOME/.local/share/icons/hicolor"
  mkdir -p "$icon_root"

  local size
  for size in 16 24 32 48 64 128 256; do
    local src="$WISPR_DIR/icons/wispr-${size}.png"
    local dst_dir="$icon_root/${size}x${size}/apps"
    if [ -f "$src" ]; then
      mkdir -p "$dst_dir"
      cp "$src" "$dst_dir/wispr.png"
    fi
  done

  command -v gtk-update-icon-cache >/dev/null 2>&1 && \
    gtk-update-icon-cache -f -t "$icon_root" 2>/dev/null || true
}

install_desktop_entry() {
  log "Installing desktop entry..."
  local apps_dir="$HOME/.local/share/applications"
  local desktop_file="$apps_dir/wispr.desktop"
  mkdir -p "$apps_dir"

  local template="$WISPR_DIR/packaging/wispr.desktop"
  if [ -f "$template" ]; then
    sed "s|@WISPR_DIR@|$WISPR_DIR|g" "$template" > "$desktop_file"
  else
    cat > "$desktop_file" <<EOF
[Desktop Entry]
Type=Application
Name=Wispr
GenericName=Voice Transcription
Comment=Voice to text using local Whisper model
Exec=$WISPR_DIR/run.sh start
Icon=wispr
Terminal=false
Categories=Utility;Audio;Accessibility;
Keywords=voice;transcription;speech;whisper;dictation;
StartupNotify=false
EOF
  fi

  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$apps_dir" 2>/dev/null || true
}

install_autostart_entry() {
  mkdir -p "$HOME/.config/autostart"
  cp "$HOME/.local/share/applications/wispr.desktop" "$HOME/.config/autostart/wispr.desktop"
  log "Autostart enabled"
}

remove_autostart_entry() {
  rm -f "$HOME/.config/autostart/wispr.desktop"
}

main() {
  local sess pm
  sess="$(session_type)"
  pm="$(detect_pkg_manager)"

  log "Installing from: $WISPR_DIR"
  log "Session detected: $sess"

  if [ "$SKIP_SYSTEM_DEPS" -eq 0 ] && ! check_python_and_gi; then
    warn "Missing required system dependencies (python3/gi/gtk/appindicator)."

    local proceed_install=1
    if [ "$NON_INTERACTIVE" -eq 0 ]; then
      read -r -p "Try installing dependencies automatically via $pm? [Y/n] " ans
      if [[ "$ans" =~ ^[Nn]$ ]]; then
        proceed_install=0
      fi
    fi

    if [ "$proceed_install" -eq 1 ]; then
      if ! install_system_packages "$pm" "$sess"; then
        warn "Automatic dependency installation failed or unsupported."
      fi
    fi

    # If user can run sudo, ensure input group exists and user membership is set.
    if have_sudo; then
      run_privileged groupadd -f input >/dev/null 2>&1 || true
      if ! id -nG "$USER" | tr ' ' '\n' | grep -qx input; then
        run_privileged usermod -aG input "$USER" >/dev/null 2>&1 || true
      fi
    fi

    if ! check_python_and_gi; then
      err "Required system dependencies are still missing."
      show_manual_deps_help
      exit 1
    fi
  fi

  log "System dependencies look good"

  local venv_dir="$WISPR_DIR/.venv"
  if [ ! -d "$venv_dir" ]; then
    log "Creating virtual environment..."
    python3 -m venv --system-site-packages "$venv_dir"
  fi

  log "Installing Python dependencies..."
  "$venv_dir/bin/pip" install --upgrade pip
  "$venv_dir/bin/pip" install -r "$WISPR_DIR/requirements.txt"

  mkdir -p "$HOME/.local/bin"
  ln -sf "$WISPR_DIR/run.sh" "$HOME/.local/bin/wispr"

  install_icons
  install_desktop_entry

  if should_enable_autostart; then
    install_autostart_entry
  else
    remove_autostart_entry
  fi

  if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    warn "~/.local/bin is not in PATH. Add this to your shell rc:"
    echo '  export PATH="$HOME/.local/bin:$PATH"'
  fi

  if ! id -nG "$USER" | tr ' ' '\n' | grep -qx input; then
    warn "User '$USER' is not in input group. Hotkey listener may fail."
    echo "  Add with: sudo usermod -aG input $USER"
    echo "  Then log out and log back in."
  fi

  cat <<EOF

============================================
Installation complete!
============================================

Commands:
  wispr start
  wispr stop
  wispr status
  wispr log

Hotkey (default): RightCtrl+Space (plus Acer Nitro key fallback)
EOF
}

main "$@"
