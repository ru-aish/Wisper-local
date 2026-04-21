#!/usr/bin/env python3
"""
Wispr Tray - Separate process for system tray icon
Communicates with main wispr process via simple file-based IPC
"""

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("AyatanaAppIndicator3", "0.1")

from gi.repository import Gtk, GLib, AyatanaAppIndicator3 as AppIndicator
import os
import sys
import signal
import time

WISPR_DIR = os.path.dirname(os.path.abspath(__file__))
STATUS_FILE = os.path.expanduser("~/.local/share/wispr/status")
PID_FILE = os.path.expanduser("~/.local/share/wispr/wispr.pid")
ICON_DIR = os.path.join(WISPR_DIR, "icons")


class WisprTray:
    def __init__(self):
        self.indicator = None
        self.status_item = None
        self.last_status = ""

    def init(self):
        # Create indicator - use icon theme directory
        self.indicator = AppIndicator.Indicator.new(
            "wispr-local",
            "wispr-gray",  # Icon name without path/extension
            AppIndicator.IndicatorCategory.APPLICATION_STATUS,
        )
        # Set icon theme path so it can find our icons
        self.indicator.set_icon_theme_path(ICON_DIR)
        self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.indicator.set_title("Wispr")

        # Create menu
        self.menu = Gtk.Menu()

        # Status item
        self.status_item = Gtk.MenuItem(label="Status: Starting...")
        self.status_item.set_sensitive(False)
        self.menu.append(self.status_item)

        # Separator
        self.menu.append(Gtk.SeparatorMenuItem())

        # Exit item
        exit_item = Gtk.MenuItem(label="Exit")
        exit_item.connect("activate", self.on_exit)
        self.menu.append(exit_item)

        self.menu.show_all()
        self.indicator.set_menu(self.menu)

        # Start status polling
        GLib.timeout_add(500, self.poll_status)

        return True

    def poll_status(self):
        """Poll status file and update icon"""
        try:
            if os.path.exists(STATUS_FILE):
                with open(STATUS_FILE, "r") as f:
                    status = f.read().strip()

                if status != self.last_status:
                    self.last_status = status
                    self.update_status(status)
        except:
            pass

        return True  # Continue polling

    def update_status(self, status):
        """Update icon based on status"""
        if status == "loading":
            icon = "wispr-orange"
            text = "Loading model..."
        elif status == "ready":
            icon = "wispr-green"
            text = "Ready (RightCtrl+Space)"
        elif status == "recording":
            icon = "wispr-red"
            text = "Recording..."
        elif status == "transcribing":
            icon = "wispr-orange"
            text = "Transcribing..."
        elif status == "error":
            icon = "wispr-red"
            text = "Model load failed (check log)"
        else:
            icon = "wispr-gray"
            text = "Idle"

        icon_path = icon  # Just the icon name, not full path
        self.indicator.set_icon(icon_path)
        self.status_item.set_label(f"Status: {text}")

    def on_exit(self, widget):
        """Exit wispr"""
        # Kill main wispr process
        if os.path.exists(PID_FILE):
            try:
                with open(PID_FILE, "r") as f:
                    pid = int(f.read().strip())
                os.kill(pid, signal.SIGTERM)
            except:
                pass

        Gtk.main_quit()

    def run(self):
        Gtk.main()


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    tray = WisprTray()
    if tray.init():
        tray.run()


if __name__ == "__main__":
    main()
