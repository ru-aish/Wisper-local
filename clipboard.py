"""
Clipboard and Paste Utilities
Handles clipboard operations and simulating paste for both X11 and Wayland
"""

import subprocess
import os
import time
from config import OUTPUT_MODE, SMART_PASTE_THRESHOLD
from config import PASTE_METHOD, PASTE_METHOD_FALLBACKS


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
                    # Also mirror to PRIMARY selection for middle-click fallback
                    try:
                        primary_process = subprocess.Popen(
                            ["xsel", "--primary", "--input"],
                            stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                        primary_process.communicate(input=text.encode("utf-8"))
                    except Exception:
                        pass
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
            if process.returncode == 0:
                try:
                    primary_process = subprocess.Popen(
                        ["xclip", "-selection", "primary", "-t", "text/plain"],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    primary_process.communicate(input=text.encode("utf-8"))
                except Exception:
                    pass
                return True
            return False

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
    """Paste at cursor position using configured method with fallbacks"""
    session = get_session_type()

    # Small delay to ensure clipboard is ready
    time.sleep(0.05)

    methods = [PASTE_METHOD] + list(PASTE_METHOD_FALLBACKS or [])

    try:
        for method in methods:
            if _paste_with_method(session, method):
                return True
        return False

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


def _paste_with_method(session, method):
    method = (method or "").lower()

    if session == "wayland":
        if method == "shift_insert":
            subprocess.run(
                ["wtype", "-M", "shift", "Insert", "-m", "shift"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True
        if method == "ctrl_v":
            subprocess.run(
                ["wtype", "-M", "ctrl", "v", "-m", "ctrl"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True
        # middle click is not reliably universal on Wayland
        return False

    # X11
    if method == "shift_insert":
        subprocess.run(
            ["xdotool", "key", "--clearmodifiers", "--delay", "30", "shift+Insert"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        return True
    if method == "ctrl_v":
        subprocess.run(
            ["xdotool", "key", "--clearmodifiers", "--delay", "30", "ctrl+v"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        return True
    if method == "middle_click":
        subprocess.run(
            ["xdotool", "click", "2"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        return True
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
            # Use xdotool type with clearmodifiers to avoid stuck Ctrl/Meta/Alt side-effects
            subprocess.run(
                ["xdotool", "type", "--clearmodifiers", "--delay", "10", "--", text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return True
    except Exception as e:
        print(f"Type error: {e}")
        return False


def copy_and_paste(text):
    """
    Output transcription using configured mode.
    - type: direct typing only
    - paste: clipboard + Ctrl+V
    - smart: type for short text, paste for long text
    """
    mode = (OUTPUT_MODE or "type").lower()

    if mode == "type":
        return type_text(text)

    if mode == "smart":
        if len(text or "") <= SMART_PASTE_THRESHOLD:
            return type_text(text)

    # paste mode (or smart long-text fallback)
    if not copy_to_clipboard(text):
        return False
    time.sleep(0.1)
    return paste_text()


def check_dependencies():
    """Check if required clipboard tools are installed"""
    session = get_session_type()
    missing = []

    mode = (OUTPUT_MODE or "type").lower()
    needs_paste_tools = mode in ("paste", "smart")
    needs_type_tools = mode in ("type", "smart")

    if session == "wayland":
        if needs_paste_tools:
            try:
                subprocess.run(["which", "wl-copy"], capture_output=True, check=True)
            except subprocess.CalledProcessError:
                missing.append("wl-clipboard (provides wl-copy)")
        if needs_type_tools or needs_paste_tools:
            try:
                subprocess.run(["which", "wtype"], capture_output=True, check=True)
            except subprocess.CalledProcessError:
                missing.append("wtype")
    else:
        if needs_paste_tools:
            try:
                subprocess.run(["which", "xclip"], capture_output=True, check=True)
            except subprocess.CalledProcessError:
                missing.append("xclip")
        if needs_type_tools or needs_paste_tools:
            try:
                subprocess.run(["which", "xdotool"], capture_output=True, check=True)
            except subprocess.CalledProcessError:
                missing.append("xdotool")

    return missing
