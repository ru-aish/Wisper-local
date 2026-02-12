"""
Overlay Window
GTK-based overlay with animated bars that react to audio amplitude
Works on both X11 and Wayland (with gtk4-layer-shell)
"""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")

from gi.repository import Gtk, Gdk, GLib
import cairo
import math
import random
import os
import subprocess

from config import (
    OVERLAY_WIDTH,
    OVERLAY_HEIGHT,
    OVERLAY_MARGIN_BOTTOM,
    OVERLAY_BG_COLOR,
    OVERLAY_BAR_COLOR,
    OVERLAY_BAR_COUNT,
    OVERLAY_BAR_WIDTH,
    OVERLAY_BAR_GAP,
    OVERLAY_BAR_MIN_HEIGHT,
    OVERLAY_BAR_MAX_HEIGHT,
    OVERLAY_CORNER_RADIUS,
)

# Try to import layer shell for Wayland support
try:
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gtk4LayerShell

    HAS_LAYER_SHELL = True
except (ValueError, ImportError):
    HAS_LAYER_SHELL = False


class OverlayWindow(Gtk.Window):
    def __init__(self, amplitude_callback=None, click_callback=None):
        """
        Create overlay window

        Args:
            amplitude_callback: Function that returns current amplitude (0.0-1.0)
        """
        super().__init__()

        self.amplitude_callback = amplitude_callback
        self.bar_heights = [OVERLAY_BAR_MIN_HEIGHT] * OVERLAY_BAR_COUNT
        self.target_heights = [OVERLAY_BAR_MIN_HEIGHT] * OVERLAY_BAR_COUNT
        self.animation_id = None
        self.x11_keepalive_id = None
        self.is_visible = False
        self.click_callback = click_callback
        self.is_wayland = False

        self._setup_window()
        self._setup_drawing()

    def _setup_window(self):
        """Configure window properties"""
        self.set_title("Wispr")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_focusable(False)
        self.set_can_focus(False)
        self.set_hide_on_close(True)
        self.set_default_size(OVERLAY_WIDTH, OVERLAY_HEIGHT)

        # Start hidden
        self.set_visible(False)

        # Check if we're on Wayland and have layer shell
        session_type = os.environ.get("XDG_SESSION_TYPE", "").lower()
        is_wayland = session_type == "wayland" or os.environ.get("WAYLAND_DISPLAY")
        self.is_wayland = bool(is_wayland and HAS_LAYER_SHELL)

        if self.is_wayland:
            self._setup_layer_shell()
        else:
            self._setup_x11_hints()

    def _setup_layer_shell(self):
        """Configure Wayland layer shell for overlay behavior"""
        Gtk4LayerShell.init_for_window(self)
        Gtk4LayerShell.set_layer(self, Gtk4LayerShell.Layer.OVERLAY)
        Gtk4LayerShell.set_anchor(self, Gtk4LayerShell.Edge.BOTTOM, True)
        Gtk4LayerShell.set_margin(
            self, Gtk4LayerShell.Edge.BOTTOM, OVERLAY_MARGIN_BOTTOM
        )
        # Keep this as a non-app utility overlay window.
        if hasattr(Gtk4LayerShell, "set_namespace"):
            Gtk4LayerShell.set_namespace(self, "wispr-overlay")
        Gtk4LayerShell.set_keyboard_mode(self, Gtk4LayerShell.KeyboardMode.NONE)
        self.set_valign(Gtk.Align.END)
        self.set_halign(Gtk.Align.CENTER)

    def _setup_x11_hints(self):
        """Configure X11 window hints for overlay behavior"""
        # These are set after window is realized
        self.connect("realize", self._on_realize_x11)
        # Connect to show to set position each time
        self.connect("show", self._on_show_x11)

    def _on_realize_x11(self, widget):
        """Set X11 specific properties after window is realized"""
        # Make window skip taskbar/pager
        self.set_can_focus(False)
        self._apply_x11_window_hints()

    def _apply_x11_window_hints(self):
        """Best-effort X11 hints to keep overlay non-app-like and pinned."""
        try:
            xid = self._get_x11_window_id()
            if not xid:
                return

            subprocess.run(
                [
                    "xprop",
                    "-id",
                    str(xid),
                    "-f",
                    "_NET_WM_STATE",
                    "32a",
                    "-set",
                    "_NET_WM_STATE",
                    "_NET_WM_STATE_SKIP_TASKBAR,_NET_WM_STATE_SKIP_PAGER,_NET_WM_STATE_ABOVE,_NET_WM_STATE_STICKY",
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                [
                    "xprop",
                    "-id",
                    str(xid),
                    "-f",
                    "_NET_WM_WINDOW_TYPE",
                    "32a",
                    "-set",
                    "_NET_WM_WINDOW_TYPE",
                    "_NET_WM_WINDOW_TYPE_UTILITY",
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                [
                    "wmctrl",
                    "-i",
                    "-r",
                    str(xid),
                    "-b",
                    "add,above,sticky,skip_taskbar,skip_pager",
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    def _get_x11_window_id(self):
        """Return X11 window id if available."""
        surface = self.get_surface()
        if not surface:
            return None
        if hasattr(surface, "get_xid"):
            return surface.get_xid()
        return None

    def _position_x11_window(self):
        """Force bottom-center position on X11."""
        try:
            xid = self._get_x11_window_id()
            if not xid:
                return

            display = Gdk.Display.get_default()
            if not display:
                return
            monitors = display.get_monitors()
            if monitors.get_n_items() <= 0:
                return
            monitor = monitors.get_item(0)
            geometry = monitor.get_geometry()

            x = geometry.x + (geometry.width - OVERLAY_WIDTH) // 2
            y = geometry.y + geometry.height - OVERLAY_HEIGHT - OVERLAY_MARGIN_BOTTOM

            subprocess.run(
                ["xdotool", "windowmove", str(xid), str(x), str(y)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    def _enforce_x11_overlay_state(self):
        """Re-apply hints/position after mapping to resist WM restacking."""
        if not self.is_visible:
            return False
        self._apply_x11_window_hints()
        self._position_x11_window()
        return True

    def _on_show_x11(self, widget):
        """Position window when shown on X11"""
        # Wait a tick so X11 window exists before forcing state/position.
        GLib.timeout_add(60, self._enforce_x11_overlay_state)

    def _setup_drawing(self):
        """Setup drawing area for the animated bars"""
        self.drawing_area = Gtk.DrawingArea()
        self.drawing_area.set_content_width(OVERLAY_WIDTH)
        self.drawing_area.set_content_height(OVERLAY_HEIGHT)
        self.drawing_area.set_draw_func(self._on_draw)
        self.drawing_area.set_focusable(False)

        self.set_child(self.drawing_area)

        click = Gtk.GestureClick.new()
        click.connect("pressed", self._on_overlay_clicked)
        self.drawing_area.add_controller(click)

        # Make window transparent
        self.add_css_class("transparent-window")

        # Add CSS for transparency
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(b"""
            .transparent-window {
                background: transparent;
            }
        """)

        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _on_overlay_clicked(self, gesture, n_press, x, y):
        """Allow stopping recording by clicking the visible wavebar."""
        if self.is_visible and self.click_callback:
            self.click_callback()

    def _on_draw(self, area, cr, width, height):
        """Draw the pill-shaped background and animated bars"""
        # Clear with transparency
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()

        cr.set_operator(cairo.OPERATOR_OVER)

        # Draw pill-shaped background
        self._draw_rounded_rect(cr, 0, 0, width, height, OVERLAY_CORNER_RADIUS)
        cr.set_source_rgba(*OVERLAY_BG_COLOR)
        cr.fill()

        # Draw bars
        self._draw_bars(cr, width, height)

    def _draw_rounded_rect(self, cr, x, y, width, height, radius):
        """Draw a rounded rectangle path"""
        cr.new_path()
        cr.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
        cr.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
        cr.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
        cr.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
        cr.close_path()

    def _draw_bars(self, cr, width, height):
        """Draw the animated vertical bars"""
        total_bars_width = (
            OVERLAY_BAR_COUNT * OVERLAY_BAR_WIDTH
            + (OVERLAY_BAR_COUNT - 1) * OVERLAY_BAR_GAP
        )
        start_x = (width - total_bars_width) / 2
        center_y = height / 2

        cr.set_source_rgba(*OVERLAY_BAR_COLOR)

        for i, bar_height in enumerate(self.bar_heights):
            x = start_x + i * (OVERLAY_BAR_WIDTH + OVERLAY_BAR_GAP)
            y = center_y - bar_height / 2

            # Draw rounded bar
            radius = OVERLAY_BAR_WIDTH / 2
            self._draw_rounded_rect(cr, x, y, OVERLAY_BAR_WIDTH, bar_height, radius)
            cr.fill()

    def _update_animation(self):
        """Update bar heights based on audio amplitude"""
        if not self.is_visible:
            return False

        # Get current amplitude
        amplitude = 0.0
        if self.amplitude_callback:
            amplitude = self.amplitude_callback()

        # Make amplitude more responsive - apply curve to make it more haptic
        # Square root makes small sounds more visible, power makes loud sounds pop more
        amplitude = min(1.0, amplitude * 2.5)  # Boost sensitivity
        amplitude = math.pow(amplitude, 0.7)  # Apply curve for better response

        # Update target heights with randomness for organic feel
        for i in range(OVERLAY_BAR_COUNT):
            # Create wave-like pattern with faster movement
            time_factor = GLib.get_monotonic_time() / 100000  # Faster wave
            wave_offset = math.sin(i * 0.8 + time_factor) * 0.4

            # More dramatic variation between bars
            bar_variation = math.sin(i * 1.5 + time_factor * 1.3) * 0.3

            # Base height from amplitude
            base = (
                OVERLAY_BAR_MIN_HEIGHT
                + (OVERLAY_BAR_MAX_HEIGHT - OVERLAY_BAR_MIN_HEIGHT) * amplitude
            )

            # Add random jitter for more lively feel
            jitter = (
                random.uniform(-0.15, 0.15)
                * (OVERLAY_BAR_MAX_HEIGHT - OVERLAY_BAR_MIN_HEIGHT)
                * amplitude
            )

            self.target_heights[i] = max(
                OVERLAY_BAR_MIN_HEIGHT,
                min(
                    OVERLAY_BAR_MAX_HEIGHT,
                    base * (1 + wave_offset + bar_variation) + jitter,
                ),
            )

        # Faster easing for more responsive feel
        for i in range(OVERLAY_BAR_COUNT):
            diff = self.target_heights[i] - self.bar_heights[i]
            self.bar_heights[i] += diff * 0.5  # Faster easing (was 0.3)

        # Redraw
        self.drawing_area.queue_draw()

        return True  # Continue animation

    def show_overlay(self):
        """Show the overlay window and start animation"""
        if self.is_visible:
            return

        self.is_visible = True

        # Reset bar heights
        self.bar_heights = [OVERLAY_BAR_MIN_HEIGHT] * OVERLAY_BAR_COUNT

        # Show window using set_visible (more reliable than present/hide)
        self.set_visible(True)
        if not self.is_wayland:
            GLib.timeout_add(60, self._enforce_x11_overlay_state)
            if self.x11_keepalive_id is None:
                self.x11_keepalive_id = GLib.timeout_add(
                    500, self._enforce_x11_overlay_state
                )

        # Start animation loop (60fps target)
        if self.animation_id is None:
            self.animation_id = GLib.timeout_add(16, self._update_animation)

    def hide_overlay(self):
        """Hide the overlay window and stop animation"""
        if not self.is_visible:
            return

        self.is_visible = False

        # Stop animation
        if self.animation_id:
            GLib.source_remove(self.animation_id)
            self.animation_id = None
        if self.x11_keepalive_id:
            GLib.source_remove(self.x11_keepalive_id)
            self.x11_keepalive_id = None

        # Hide window using set_visible
        self.set_visible(False)


class OverlayController:
    """
    Controller to manage overlay window from non-GTK threads
    """

    def __init__(self, amplitude_callback=None, click_callback=None):
        self.amplitude_callback = amplitude_callback
        self.click_callback = click_callback
        self.window = None
        self._initialized = False

    def init_in_main_thread(self):
        """Initialize the overlay window (must be called from GTK main thread)"""
        self.window = OverlayWindow(
            amplitude_callback=self.amplitude_callback,
            click_callback=self.click_callback,
        )
        self._initialized = True

    def show(self):
        """Show overlay (thread-safe)"""
        if self.window:
            GLib.idle_add(self.window.show_overlay)

    def hide(self):
        """Hide overlay (thread-safe) - uses high priority to hide immediately"""
        if self.window:
            GLib.idle_add(self.window.hide_overlay, priority=GLib.PRIORITY_HIGH)

    def is_visible(self):
        """Check if overlay is visible"""
        return self.window and self.window.is_visible
