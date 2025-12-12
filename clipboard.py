"""
Clipboard and Paste Utilities
Handles clipboard operations and simulating paste for both X11 and Wayland
"""

import subprocess
import os
import time


def get_session_type():
    """Detect if running on X11 or Wayland"""
    session = os.environ.get("XDG_SESSION_TYPE", "").lower()
    if session == "wayland":
        return "wayland"
    elif session == "x11":
        return "x11"

    # Fallback detection
    if os.environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    if os.environ.get("DISPLAY"):
        return "x11"

    return "x11"  # Default to X11


def copy_to_clipboard(text):
    """Copy text to clipboard as plain text only"""
    session = get_session_type()

    try:
        if session == "wayland":
            # Use wl-copy for Wayland - explicitly set type to text/plain
            process = subprocess.Popen(
                ["wl-copy", "--type", "text/plain"],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            process.communicate(input=text.encode("utf-8"))
            return process.returncode == 0
        else:
            # Use xsel for X11 - cleaner plain text handling than xclip
            # Try xsel first, fall back to xclip
            try:
                process = subprocess.Popen(
                    ["xsel", "--clipboard", "--input"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                process.communicate(input=text.encode("utf-8"))
                if process.returncode == 0:
                    return True
            except FileNotFoundError:
                pass

            # Fallback to xclip
            process = subprocess.Popen(
                ["xclip", "-selection", "clipboard", "-t", "text/plain"],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            process.communicate(input=text.encode("utf-8"))
            return process.returncode == 0

    except FileNotFoundError as e:
        tool = "wl-copy" if session == "wayland" else "xclip/xsel"
        print(f"Error: {tool} not found. Please install it.")
        print(
            f"  For Wayland: sudo pacman -S wl-clipboard (or apt install wl-clipboard)"
        )
        print(f"  For X11: sudo pacman -S xsel xclip (or apt install xsel xclip)")
        return False
    except Exception as e:
        print(f"Clipboard error: {e}")
        return False
    except Exception as e:
        print(f"Clipboard error: {e}")
        return False


def paste_text():
    """Simulate Ctrl+V to paste at cursor position"""
    session = get_session_type()

    # Small delay to ensure clipboard is ready
    time.sleep(0.05)

    try:
        if session == "wayland":
            # Use wtype for Wayland
            subprocess.run(
                ["wtype", "-M", "ctrl", "v", "-m", "ctrl"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True
        else:
            # Use xdotool for X11 - add delay for reliability
            time.sleep(0.05)
            subprocess.run(
                ["xdotool", "key", "--delay", "50", "ctrl+v"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True

    except FileNotFoundError:
        tool = "wtype" if session == "wayland" else "xdotool"
        print(f"Error: {tool} not found. Please install it.")
        print(f"  For Wayland: sudo pacman -S wtype (or build from source)")
        print(f"  For X11: sudo pacman -S xdotool (or apt install xdotool)")
        return False
    except subprocess.CalledProcessError as e:
        print(f"Paste simulation failed: {e}")
        return False
    except Exception as e:
        print(f"Paste error: {e}")
        return False


def type_text(text):
    """Directly type text at cursor position using xdotool/wtype"""
    session = get_session_type()

    if not text:
        return True

    try:
        if session == "wayland":
            subprocess.run(
                ["wtype", text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True
        else:
            # Use xdotool type - handles special characters better
            subprocess.run(
                ["xdotool", "type", "--delay", "10", "--", text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True
    except Exception as e:
        print(f"Type error: {e}")
        return False


def copy_and_paste(text):
    """Copy text to clipboard and paste it"""
    # Copy to clipboard as plain text
    if not copy_to_clipboard(text):
        return False

    # Small delay to ensure clipboard is ready
    time.sleep(0.1)

    # Paste with Ctrl+V
    return paste_text()


def check_dependencies():
    """Check if required clipboard tools are installed"""
    session = get_session_type()
    missing = []

    if session == "wayland":
        # Check wl-copy
        try:
            subprocess.run(["which", "wl-copy"], capture_output=True, check=True)
        except subprocess.CalledProcessError:
            missing.append("wl-clipboard (provides wl-copy)")

        # Check wtype
        try:
            subprocess.run(["which", "wtype"], capture_output=True, check=True)
        except subprocess.CalledProcessError:
            missing.append("wtype")
    else:
        # Check xclip
        try:
            subprocess.run(["which", "xclip"], capture_output=True, check=True)
        except subprocess.CalledProcessError:
            missing.append("xclip")

        # Check xdotool
        try:
            subprocess.run(["which", "xdotool"], capture_output=True, check=True)
        except subprocess.CalledProcessError:
            missing.append("xdotool")

    return missing
