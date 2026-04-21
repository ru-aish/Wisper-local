#!/usr/bin/env bash
# Wispr Local Launcher
# Runs as a background daemon with system tray

set -euo pipefail

# Get script directory (works even if called via symlink)
SOURCE="${BASH_SOURCE[0]}"
while [ -L "$SOURCE" ]; do
    DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"
    SOURCE="$(readlink "$SOURCE")"
    [[ $SOURCE != /* ]] && SOURCE="$DIR/$SOURCE"
done
WISPR_DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"

VENV_PYTHON="$WISPR_DIR/.venv/bin/python"
PIP_BIN="$WISPR_DIR/.venv/bin/pip"
LOG_FILE="$HOME/.local/share/wispr/wispr.log"
PID_FILE="$HOME/.local/share/wispr/wispr.pid"

# Create log directory
mkdir -p "$(dirname "$LOG_FILE")"

# Add local CUDA 12 libraries
if [ -d "$WISPR_DIR/cuda-libs" ]; then
    export LD_LIBRARY_PATH="$WISPR_DIR/cuda-libs:${LD_LIBRARY_PATH:-}"
fi

# Hugging Face download/network tolerances (helps avoid model-load stalls)
export HF_HUB_ETAG_TIMEOUT="${HF_HUB_ETAG_TIMEOUT:-120}"
export HF_HUB_DOWNLOAD_TIMEOUT="${HF_HUB_DOWNLOAD_TIMEOUT:-1800}"
export HF_HUB_DISABLE_XET="${HF_HUB_DISABLE_XET:-1}"
export WISPR_MODEL_PREFETCH_TIMEOUT="${WISPR_MODEL_PREFETCH_TIMEOUT:-1800}"

is_running() {
    if [ -f "$PID_FILE" ]; then
        local pid
        pid="$(cat "$PID_FILE")"
        if ps -p "$pid" > /dev/null 2>&1; then
            echo "$pid"
            return 0
        fi
        rm -f "$PID_FILE"
    fi

    local pid
    pid="$(pgrep -f "python.*wispr\\.py" | head -1 || true)"
    if [ -n "$pid" ]; then
        echo "$pid"
        return 0
    fi

    return 1
}

stop_wispr() {
    if [ -f "$PID_FILE" ]; then
        local pid
        pid="$(cat "$PID_FILE")"
        if ps -p "$pid" > /dev/null 2>&1; then
            kill "$pid" 2>/dev/null || true
        fi
        rm -f "$PID_FILE"
    fi

    pkill -f "python.*wispr\\.py" 2>/dev/null || true
    pkill -f "python.*tray_process\\.py" 2>/dev/null || true
    rm -f "$HOME/.local/share/wispr/status"
}

ensure_runtime_ready() {
    if [ ! -x "$VENV_PYTHON" ]; then
        echo "Virtual environment not found. Creating..."
        /usr/bin/env python3 -m venv --system-site-packages "$WISPR_DIR/.venv"
    fi

    "$PIP_BIN" install --upgrade pip >/dev/null

    # Ensure required dependencies exist even if venv already exists.
    if ! "$VENV_PYTHON" -c "import faster_whisper, sounddevice, numpy, scipy, evdev, pystray, PIL" >/dev/null 2>&1; then
        echo "Wispr dependencies missing. Installing from requirements.txt..."
        if ! "$PIP_BIN" install -r "$WISPR_DIR/requirements.txt"; then
            echo "Failed to install Wispr dependencies."
            echo "Check internet connectivity, then run:"
            echo "  $PIP_BIN install -r $WISPR_DIR/requirements.txt"
            exit 1
        fi
    fi
}

case "${1:-start}" in
    start)
        ensure_runtime_ready

        RUNNING_PID="$(is_running || true)"
        if [ -n "$RUNNING_PID" ]; then
            echo "Wispr is already running (PID: $RUNNING_PID)"
            echo "Use 'wispr stop' to stop it first, or right-click tray icon → Exit"
            exit 0
        fi

        echo "Starting Wispr..."
        nohup "$VENV_PYTHON" -u "$WISPR_DIR/wispr.py" > "$LOG_FILE" 2>&1 &
        echo $! > "$PID_FILE"
        echo "Wispr started (PID: $!)"
        echo "Press RightCtrl+Space (or Nitro key) to record"
        ;;
    stop)
        RUNNING_PID="$(is_running || true)"
        if [ -n "$RUNNING_PID" ]; then
            stop_wispr
            echo "Wispr stopped"
        else
            echo "Wispr is not running"
        fi
        ;;
    restart)
        "$0" stop
        sleep 1
        "$0" start
        ;;
    status)
        RUNNING_PID="$(is_running || true)"
        if [ -n "$RUNNING_PID" ]; then
            echo "Wispr is running (PID: $RUNNING_PID)"
        else
            echo "Wispr is not running"
        fi
        ;;
    log)
        touch "$LOG_FILE"
        tail -f "$LOG_FILE"
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|log}"
        exit 1
        ;;
esac
