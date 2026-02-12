#!/bin/bash
# Wispr Local Launcher
# Runs as a background daemon with system tray

# Get script directory (works even if called via symlink)
SOURCE="${BASH_SOURCE[0]}"
while [ -L "$SOURCE" ]; do
    DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"
    SOURCE="$(readlink "$SOURCE")"
    [[ $SOURCE != /* ]] && SOURCE="$DIR/$SOURCE"
done
WISPR_DIR="/home/rudra/Code/tests/wisper-trancription/wispr-local"
VENV_PYTHON="$WISPR_DIR/.venv/bin/python"
LOG_FILE="$HOME/.local/share/wispr/wispr.log"
PID_FILE="$HOME/.local/share/wispr/wispr.pid"

# Create log directory
mkdir -p "$(dirname "$LOG_FILE")"

# Add local CUDA 12 libraries
if [ -d "$WISPR_DIR/cuda-libs" ]; then
    export LD_LIBRARY_PATH="$WISPR_DIR/cuda-libs:$LD_LIBRARY_PATH"
fi

# Function to check if wispr is running
is_running() {
    # Check PID file first
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null 2>&1; then
            echo "$PID"
            return 0
        fi
        # Stale PID file
        rm -f "$PID_FILE"
    fi
    
    # Also check by process name (in case PID file is missing)
    PID=$(pgrep -f "python.*wispr\.py" | head -1)
    if [ -n "$PID" ]; then
        echo "$PID"
        return 0
    fi
    
    return 1
}

# Function to stop wispr
stop_wispr() {
    # Kill main process
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null 2>&1; then
            kill "$PID" 2>/dev/null
        fi
        rm -f "$PID_FILE"
    fi
    
    # Kill any remaining wispr processes
    pkill -f "python.*wispr\.py" 2>/dev/null
    
    # Kill tray process
    pkill -f "python.*tray_process\.py" 2>/dev/null
    
    # Clean up status file
    rm -f "$HOME/.local/share/wispr/status"
}

ensure_runtime_ready() {
    # Create venv if needed
    if [ ! -f "$VENV_PYTHON" ]; then
        echo "Virtual environment not found. Creating..."
        /usr/bin/python3 -m venv --system-site-packages "$WISPR_DIR/.venv"
        "$WISPR_DIR/.venv/bin/pip" install --upgrade pip
        "$WISPR_DIR/.venv/bin/pip" install -r "$WISPR_DIR/requirements.txt"
    fi

    # Ensure required dependencies exist even if venv already exists.
    # Keep this check lightweight to avoid importing heavy runtime modules.
    if ! "$VENV_PYTHON" -c "import sounddevice, numpy, scipy, evdev, pystray, PIL" >/dev/null 2>&1; then
        echo "Wispr dependencies missing. Installing from requirements.txt..."
        if ! "$WISPR_DIR/.venv/bin/pip" install -r "$WISPR_DIR/requirements.txt"; then
            echo "Failed to install Wispr dependencies."
            echo "Check internet connectivity, then run:"
            echo "  $WISPR_DIR/.venv/bin/pip install -r $WISPR_DIR/requirements.txt"
            exit 1
        fi
    fi
}

# Handle commands
case "${1:-start}" in
    start)
        ensure_runtime_ready

        # Check if already running
        RUNNING_PID=$(is_running)
        if [ -n "$RUNNING_PID" ]; then
            echo "Wispr is already running (PID: $RUNNING_PID)"
            echo "Use 'wispr stop' to stop it first, or right-click tray icon → Exit"
            exit 0
        fi
        
        echo "Starting Wispr..."
        nohup "$VENV_PYTHON" -u "$WISPR_DIR/wispr.py" > "$LOG_FILE" 2>&1 &
        echo $! > "$PID_FILE"
        echo "Wispr started (PID: $!)"
        echo "Press Win+Space to record"
        ;;
    stop)
        RUNNING_PID=$(is_running)
        if [ -n "$RUNNING_PID" ]; then
            stop_wispr
            echo "Wispr stopped"
        else
            echo "Wispr is not running"
        fi
        ;;
    restart)
        $0 stop
        sleep 1
        $0 start
        ;;
    status)
        RUNNING_PID=$(is_running)
        if [ -n "$RUNNING_PID" ]; then
            echo "Wispr is running (PID: $RUNNING_PID)"
        else
            echo "Wispr is not running"
        fi
        ;;
    log)
        tail -f "$LOG_FILE"
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|log}"
        exit 1
        ;;
esac
