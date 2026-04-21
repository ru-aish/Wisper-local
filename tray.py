"""
System Tray Icon for Wispr Local
Shows status and provides quit/exit option
Uses pystray for cross-desktop compatibility
"""

import threading
import os
from PIL import Image, ImageDraw, ImageFont

# Force pystray to use xorg backend to avoid GTK3/GTK4 conflict
os.environ["PYSTRAY_BACKEND"] = "xorg"

try:
    import pystray
    from pystray import MenuItem as Item

    HAS_PYSTRAY = True
except ImportError:
    HAS_PYSTRAY = False
    pystray = None
    Item = None


def create_w_icon(color="white", bg_color=None, size=64):
    """Create a W icon for the tray"""
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Color mapping
    colors = {
        "white": (255, 255, 255, 255),
        "green": (76, 175, 80, 255),
        "red": (244, 67, 54, 255),
        "orange": (255, 152, 0, 255),
        "gray": (158, 158, 158, 255),
    }
    text_color = colors.get(color, colors["white"])

    # Draw background circle if specified
    if bg_color:
        bg = colors.get(bg_color, (40, 40, 40, 255))
        draw.ellipse([2, 2, size - 2, size - 2], fill=bg)

    # Draw W letter - using polygon for crisp look
    # W shape points (scaled to size)
    s = size / 64  # scale factor
    w_points = [
        # Left stroke
        (8 * s, 12 * s),
        (16 * s, 52 * s),
        (24 * s, 28 * s),
        # Middle
        (32 * s, 52 * s),
        # Right side (mirror)
        (40 * s, 28 * s),
        (48 * s, 52 * s),
        (56 * s, 12 * s),
        # Top right
        (48 * s, 12 * s),
        (42 * s, 40 * s),
        (32 * s, 20 * s),
        # Back through middle
        (22 * s, 40 * s),
        (16 * s, 12 * s),
    ]
    draw.polygon(w_points, fill=text_color)

    return image


class TrayIcon:
    """System tray icon using pystray"""

    def __init__(self, on_quit_callback=None):
        self.on_quit_callback = on_quit_callback
        self.icon = None
        self.status = "idle"
        self._thread = None

    def init(self):
        """Initialize the tray icon"""
        if not HAS_PYSTRAY:
            print("Note: System tray not available (pystray not installed)")
            return False

        try:
            # Create the icon with W symbol
            self.icon = pystray.Icon(
                "wispr-local",
                create_w_icon("gray"),
                "Wispr Local - Loading...",
                menu=pystray.Menu(
                    Item("Wispr Local", None, enabled=False),
                    Item("Status: Loading...", None, enabled=False),
                    pystray.Menu.SEPARATOR,
                    Item("Exit", self._on_quit),
                ),
            )

            # Run icon in separate thread
            self._thread = threading.Thread(target=self._run_icon, daemon=True)
            self._thread.start()

            print("System tray icon created")
            return True
        except Exception as e:
            print(f"Failed to create tray icon: {e}")
            return False

    def _run_icon(self):
        """Run the icon (blocking, runs in separate thread)"""
        try:
            self.icon.run()
        except Exception as e:
            print(f"Tray icon error: {e}")

    def _on_quit(self, icon, item):
        """Handle Exit menu item"""
        print("Exit requested from tray")
        if self.icon:
            self.icon.stop()
        if self.on_quit_callback:
            self.on_quit_callback()

    def set_status(self, status, message=None):
        """Update tray icon status"""
        self.status = status

        if not self.icon:
            return

        # Update icon and tooltip based on status
        if status == "loading":
            color = "orange"
            status_text = "Loading model..."
        elif status == "ready":
            color = "green"
            status_text = "Ready (RightCtrl+Space)"
        elif status == "recording":
            color = "red"
            status_text = "Recording..."
        elif status == "transcribing":
            color = "orange"
            status_text = "Transcribing..."
        else:
            color = "gray"
            status_text = "Idle"

        if message:
            status_text = message

        try:
            # Update icon image
            self.icon.icon = create_w_icon(color)

            # Update tooltip
            self.icon.title = f"Wispr Local - {status_text}"

            # Update menu with Exit option
            self.icon.menu = pystray.Menu(
                Item("Wispr Local", None, enabled=False),
                Item(f"Status: {status_text}", None, enabled=False),
                pystray.Menu.SEPARATOR,
                Item("Exit", self._on_quit),
            )
        except Exception as e:
            # Icon might not be ready yet
            pass


class SimpleTrayIcon:
    """Fallback when pystray is not available"""

    def __init__(self, on_quit_callback=None):
        self.on_quit_callback = on_quit_callback
        self.status = "idle"

    def init(self):
        """Initialize - this is a no-op fallback"""
        print("Note: System tray not available (install pystray)")
        return False

    def set_status(self, status, message=None):
        """Update status - no-op for fallback"""
        self.status = status


def create_tray_icon(on_quit_callback=None):
    """Create appropriate tray icon based on available libraries"""
    if HAS_PYSTRAY:
        tray = TrayIcon(on_quit_callback)
    else:
        tray = SimpleTrayIcon(on_quit_callback)

    return tray
