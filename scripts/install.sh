#!/bin/bash
# Install Wispr Local - creates app entry, icons, and autostart
# Works on most Linux distributions with GTK

set -e

# Resolve project root (this script lives in scripts/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WISPR_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "Installing Wispr from: $WISPR_DIR"
echo ""

# Check dependencies
echo "Checking dependencies..."
MISSING=""

if ! command -v python3 &> /dev/null; then
    MISSING="$MISSING python3"
fi

if ! python3 -c "import gi" 2>/dev/null; then
    MISSING="$MISSING python-gobject/pygobject"
fi

if [ -n "$MISSING" ]; then
    echo "Missing dependencies:$MISSING"
    echo ""
    echo "Install them with:"
    echo "  Arch: sudo pacman -S python python-gobject gtk4"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-gi gir1.2-gtk-4.0"
    echo "  Fedora: sudo dnf install python3 python3-gobject gtk4"
    exit 1
fi

echo "Dependencies OK!"
echo ""

# Create virtual environment if needed
VENV_DIR="$WISPR_DIR/.venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment..."
    python3 -m venv --system-site-packages "$VENV_DIR"
    "$VENV_DIR/bin/pip" install --upgrade pip
    "$VENV_DIR/bin/pip" install -r "$WISPR_DIR/requirements.txt"
    echo ""
fi

# Create directories
mkdir -p "$HOME/.local/bin"
mkdir -p "$HOME/.local/share/applications"
mkdir -p "$HOME/.local/share/icons/hicolor/16x16/apps"
mkdir -p "$HOME/.local/share/icons/hicolor/24x24/apps"
mkdir -p "$HOME/.local/share/icons/hicolor/32x32/apps"
mkdir -p "$HOME/.local/share/icons/hicolor/48x48/apps"
mkdir -p "$HOME/.local/share/icons/hicolor/64x64/apps"
mkdir -p "$HOME/.local/share/icons/hicolor/128x128/apps"
mkdir -p "$HOME/.local/share/icons/hicolor/256x256/apps"

# Install icons
echo "Installing icons..."
cp "$WISPR_DIR/icons/wispr-16.png" "$HOME/.local/share/icons/hicolor/16x16/apps/wispr.png"
cp "$WISPR_DIR/icons/wispr-24.png" "$HOME/.local/share/icons/hicolor/24x24/apps/wispr.png"
cp "$WISPR_DIR/icons/wispr-32.png" "$HOME/.local/share/icons/hicolor/32x32/apps/wispr.png"
cp "$WISPR_DIR/icons/wispr-48.png" "$HOME/.local/share/icons/hicolor/48x48/apps/wispr.png"
cp "$WISPR_DIR/icons/wispr-64.png" "$HOME/.local/share/icons/hicolor/64x64/apps/wispr.png"
cp "$WISPR_DIR/icons/wispr-128.png" "$HOME/.local/share/icons/hicolor/128x128/apps/wispr.png"
cp "$WISPR_DIR/icons/wispr-256.png" "$HOME/.local/share/icons/hicolor/256x256/apps/wispr.png"

# Update icon cache
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true

# Create desktop file with correct path
echo "Installing desktop entry..."
cat > "$HOME/.local/share/applications/wispr.desktop" << EOF
[Desktop Entry]
Type=Application
Name=Wispr
GenericName=Voice Transcription
Comment=Voice to text using local Whisper model (Win+Space)
Exec=$WISPR_DIR/run.sh start
Icon=wispr
Terminal=false
Categories=Utility;Audio;Accessibility;
Keywords=voice;transcription;speech;whisper;dictation;
StartupNotify=false
EOF

# Update desktop database
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

# Create symlink to run.sh as 'wispr' command
ln -sf "$WISPR_DIR/run.sh" "$HOME/.local/bin/wispr"
echo "Created command: wispr"

# Update run.sh with correct path
sed -i "s|^WISPR_DIR=.*|WISPR_DIR=\"$WISPR_DIR\"|" "$WISPR_DIR/run.sh"

# Install autostart entry (optional)
echo ""
read -p "Enable autostart on login? [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    mkdir -p "$HOME/.config/autostart"
    cp "$HOME/.local/share/applications/wispr.desktop" "$HOME/.config/autostart/"
    echo "Autostart enabled"
fi

# Check if ~/.local/bin is in PATH
if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo ""
    echo "NOTE: Add ~/.local/bin to your PATH by adding to ~/.bashrc or ~/.zshrc:"
    echo '  export PATH="$HOME/.local/bin:$PATH"'
fi

# CUDA note
echo ""
echo "NOTE: For NVIDIA GPU acceleration:"
echo "  - CUDA 12 libraries are required"
echo "  - Create cuda-libs/ folder and symlink libcublas.so.12, libcudart.so.12"
echo "  - Or install CUDA toolkit: sudo pacman -S cuda (Arch)"

echo ""
echo "============================================"
echo "Installation complete!"
echo "============================================"
echo ""
echo "Usage:"
echo "  - Search 'Wispr' in app menu to start"
echo "  - Press Win+Space to record voice"
echo "  - Right-click tray icon (W) to Exit"
echo ""
echo "Terminal commands:"
echo "  wispr start   - Start Wispr"
echo "  wispr stop    - Stop Wispr"
echo "  wispr status  - Check if running"
echo "  wispr log     - View logs"
