# Wispr Local

A local voice transcription tool similar to [Wispr Flow](https://wisprflow.ai/), using faster-whisper for fast, private, offline transcription.

## Features

- **Global hotkey** on Linux (`RightCtrl+Space`, with optional Nitro key fallback)
- **Local & private** - all processing happens on your machine
- **Fast transcription** using faster-whisper (CUDA when available)
- **Visual feedback** - animated overlay shows recording/transcription states
- **Auto output** - type/paste/smart output modes
- **System tray** - status icon with quick Exit
- **Single instance launcher** with logs and PID tracking

## Quick Start (Linux)

```bash
git clone https://github.com/ru-aish/Wisper-local.git
cd Wisper-local
./install.sh
wispr start
```

Or search **Wispr** in your app launcher.

## Quick Start (Windows)

```powershell
Set-ExecutionPolicy Bypass -Scope Process
.\install.ps1
```

## Usage

1. Start: `wispr start`
2. Record: press `RightCtrl+Space`
3. Stop: press hotkey again
4. Exit: tray icon → **Exit**, or `wispr stop`

## Linux Requirements

- Python 3.10+
- GTK4 + GObject Introspection (and GTK3 Ayatana appindicator for tray)
- `xdotool`, `xclip`/`xsel` for X11 output automation
- `wl-clipboard` (+ optional `wtype`) on Wayland

The installer (`./install.sh`) tries to install dependencies automatically on common distros:

- Arch (`pacman`)
- Ubuntu/Debian (`apt`)
- Fedora (`dnf`)
- openSUSE (`zypper`)

If auto-install fails, it prints exact manual commands.

## Installer options

```bash
./install.sh --help
./install.sh -y --autostart
./install.sh -y --no-autostart
./install.sh --skip-system-deps
```

## Commands

```bash
wispr start
wispr stop
wispr restart
wispr status
wispr log
```

## Configuration

Edit `config.py`:

```python
MODEL_SIZE = "deepdml/faster-whisper-large-v3-turbo-ct2"  # or local model path
DEVICE = "auto"  # auto|cuda|cpu
HOTKEY_MODIFIER = "KEY_RIGHTCTRL"
HOTKEY_KEY = "KEY_SPACE"
```

You can also override model/device with env vars:

- `WISPR_MODEL`
- `WISPR_DEVICE`
- `WISPR_COMPUTE_TYPE`
- `WISPR_COMPUTE_TYPE_CPU`

## Notes on model files

- `models/` is gitignored intentionally (large artifacts).
- If no bundled local model exists, faster-whisper downloads from Hugging Face on first run.

## Troubleshooting

### No permission to read input devices

```bash
sudo usermod -aG input $USER
# then log out and back in
```

### Hotkey not working

- Ensure your user can read `/dev/input/event*`.
- Some desktop setups may reserve specific keys; try changing hotkey in `config.py`.

### Paste/type not working

- X11: ensure `xdotool` and `xclip`/`xsel` are installed.
- Wayland: ensure `wl-clipboard`; `wtype` may be needed for synthetic typing.

## License

MIT
