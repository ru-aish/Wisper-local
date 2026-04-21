"""
Global Hotkey Listener
Handles global hotkey detection using evdev (works on both X11 and Wayland)
"""

import threading
import os
import glob
from evdev import InputDevice, ecodes, list_devices
from selectors import DefaultSelector, EVENT_READ
from config import HOTKEY_MODIFIER, HOTKEY_KEY, HOTKEY_SECONDARY_KEY


class HotkeyListener:
    def __init__(self, callback):
        """
        Initialize hotkey listener

        Args:
            callback: Function to call when hotkey is pressed
        """
        self.callback = callback
        self.running = False
        self.thread = None
        self.modifier_pressed = False
        self.devices = []
        self.selector = None

    def _find_keyboard_devices(self):
        """Find all keyboard input devices"""
        keyboards = []

        for device_path in list_devices():
            try:
                device = InputDevice(device_path)
                capabilities = device.capabilities()

                # Check if device has key events
                if ecodes.EV_KEY in capabilities:
                    keys = capabilities[ecodes.EV_KEY]
                    # Check if it has typical keyboard keys
                    if ecodes.KEY_SPACE in keys and ecodes.KEY_A in keys:
                        keyboards.append(device)
                        print(f"Found keyboard: {device.name}")
            except (PermissionError, OSError) as e:
                continue

        return keyboards

    def _get_key_code(self, key_name):
        """Convert key name to evdev key code"""
        return getattr(ecodes, key_name, None)

    def _listen_loop(self):
        """Main listening loop"""
        modifier_code = self._get_key_code(HOTKEY_MODIFIER)
        key_code = self._get_key_code(HOTKEY_KEY)
        secondary_key_code = self._get_key_code(HOTKEY_SECONDARY_KEY)

        if modifier_code is None or key_code is None:
            print(
                f"Error: Invalid key codes - {HOTKEY_MODIFIER}:{modifier_code}, {HOTKEY_KEY}:{key_code}"
            )
            return
        if secondary_key_code is None:
            print(
                f"Error: Invalid secondary key code - {HOTKEY_SECONDARY_KEY}:{secondary_key_code}"
            )
            return

        self.selector = DefaultSelector()

        for device in self.devices:
            self.selector.register(device, EVENT_READ)

        print(
            f"Listening for {HOTKEY_MODIFIER} + {HOTKEY_KEY} or {HOTKEY_SECONDARY_KEY}..."
        )

        while self.running:
            try:
                for key, mask in self.selector.select(timeout=0.1):
                    device = key.fileobj

                    for event in device.read():
                        if event.type != ecodes.EV_KEY:
                            continue

                        # Track modifier key state (1=pressed, 0=released, 2=repeat)
                        if event.code == modifier_code:
                            self.modifier_pressed = event.value in (1, 2)

                        # Check for hotkey combo (key pressed while modifier held)
                        # event.value: 0=release, 1=press, 2=repeat
                        if event.code == key_code and event.value == 1:
                            if self.modifier_pressed:
                                # Trigger callback
                                if self.callback:
                                    self.callback()
                                continue

                        # Secondary hotkey (single key)
                        if event.code == secondary_key_code and event.value == 1:
                            if self.callback:
                                self.callback()

            except Exception as e:
                if self.running:
                    print(f"Hotkey listener error: {e}")
                break

        if self.selector:
            self.selector.close()

    def start(self):
        """Start listening for hotkey"""
        if self.running:
            return False

        self.devices = self._find_keyboard_devices()

        if not self.devices:
            print("Error: No keyboard devices found!")
            print("Make sure you have permission to read /dev/input devices.")
            print("Try: sudo usermod -aG input $USER")
            print("Then log out and log back in.")
            return False

        self.running = True
        self.thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()

        return True

    def stop(self):
        """Stop listening"""
        self.running = False

        if self.thread:
            self.thread.join(timeout=1.0)
            self.thread = None

        for device in self.devices:
            try:
                device.close()
            except:
                pass

        self.devices = []


def check_input_permissions():
    """Check if user has permission to read input devices"""
    test_devices = glob.glob("/dev/input/event*")

    for dev_path in test_devices[:1]:  # Just test one
        try:
            with open(dev_path, "rb"):
                return True
        except PermissionError:
            return False
        except:
            continue

    return False
