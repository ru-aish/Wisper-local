# Wispr Local

A local voice transcription tool similar to [Wispr Flow](https://wisprflow.ai/), using the Whisper Turbo model for fast, private, offline transcription.

## Features

- **Global hotkey** (Win+Space on Linux, Ctrl+Alt+Space on Windows)
- **Local & private** - all processing happens on your machine
- **Fast transcription** using faster-whisper with GPU acceleration
- **Visual feedback** - animated overlay shows recording status
- **Auto-paste** - transcription is typed at cursor position
- **System tray** - W icon with right-click to Exit
- **Single instance** - prevents multiple copies running

## Quick Start (Linux)

```bash
# Clone the repository
git clone https://github.com/yourusername/wispr-local.git
cd wispr-local

# Run the installer
./install.sh

# Start Wispr
wispr start
```

Or search "Wispr" in your application menu.

## Quick Start (Windows)

```powershell
# Run PowerShell as Administrator
Set-ExecutionPolicy Bypass -Scope Process
.\install.ps1
```

Then search "Wispr" in Start Menu.

## Usage

1. **Start**: Search "Wispr" in app menu, or run `wispr start`
2. **Record**: Press **Win+Space** (Linux) or **Ctrl+Alt+Space** (Windows)
3. **Stop**: Press the hotkey again
4. **Exit**: Right-click tray icon → Exit, or run `wispr stop`

## Requirements

### Linux

- Python 3.10+
- GTK4, GObject Introspection
- For X11: xclip, xdotool
- For Wayland: wl-clipboard, wtype

**Arch Linux:**
```bash
sudo pacman -S python python-gobject gtk4 xclip xdotool libayatana-appindicator
sudo usermod -aG input $USER  # For hotkey access
# Log out and back in
```

**Ubuntu/Debian:**
```bash
sudo apt install python3 python3-gi gir1.2-gtk-4.0 xclip xdotool gir1.2-ayatanaappindicator3-0.1
sudo usermod -aG input $USER
```

### Windows

- Python 3.10+ from [python.org](https://python.org)
- CUDA Toolkit (optional, for GPU acceleration)

### NVIDIA GPU (Recommended)

For fast transcription, you need:
- NVIDIA GPU with 4GB+ VRAM
- CUDA 12 libraries

**Linux (if not using system CUDA):**
```bash
# Create cuda-libs folder and symlink CUDA libraries
mkdir cuda-libs
ln -s /path/to/libcublas.so.12 cuda-libs/
ln -s /path/to/libcublasLt.so.12 cuda-libs/
ln -s /path/to/libcudart.so.12 cuda-libs/
```

## Commands

```bash
wispr start    # Start Wispr (runs in background)
wispr stop     # Stop Wispr
wispr restart  # Restart Wispr
wispr status   # Check if running
wispr log      # View logs (tail -f)
```

## Configuration

Edit `config.py` to customize:

```python
MODEL_SIZE = "deepdml/faster-whisper-large-v3-turbo-ct2"  # Whisper model
HOTKEY_MODIFIER = "KEY_LEFTMETA"  # Win key
HOTKEY_KEY = "KEY_SPACE"          # Space key
```

## File Structure

```
wispr-local/
├── wispr.py           # Main application (Linux)
├── wispr_windows.py   # Windows version
├── config.py          # Configuration
├── transcriber.py     # Whisper model wrapper
├── recorder.py        # Audio recording
├── overlay.py         # GTK4 visual overlay
├── hotkey.py          # Global hotkey (evdev)
├── clipboard.py       # Clipboard/paste utilities
├── tray.py            # System tray (pystray)
├── tray_process.py    # Tray as separate process (GTK3)
├── run.sh             # Linux launcher script
├── install.sh         # Linux installer wrapper
├── install.ps1        # Windows installer wrapper
├── scripts/
│   ├── install.sh     # Linux installer
│   └── install.ps1    # Windows installer
├── packaging/
│   ├── wispr.desktop  # Desktop entry template
│   └── wispr.service  # Systemd service template
├── icons/             # App icons
└── requirements.txt   # Python dependencies
```

## Troubleshooting

### "No permission to read input devices" (Linux)
```bash
sudo usermod -aG input $USER
# Log out and back in
```

### Hotkey not working
- Linux: Make sure you're in the `input` group
- Windows: Run as Administrator for first-time setup

### Transcription is slow
- Check that CUDA is being used (see logs)
- First run downloads model (~1.5GB)

### Tray icon not showing (Linux)
- KDE: Install `libayatana-appindicator`
- GNOME: Install AppIndicator extension

### Paste not working
- Linux X11: Install `xdotool`
- Linux Wayland: Install `wtype`
- Windows: Should work automatically

## Model

Uses [faster-whisper-large-v3-turbo-ct2](https://huggingface.co/deepdml/faster-whisper-large-v3-turbo-ct2) - a quantized version of Whisper Large v3 Turbo optimized for speed.

- ~1.5GB download (first run)
- ~4GB VRAM usage
- ~2-3 second transcription time for typical sentences

## License

MIT
