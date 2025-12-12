#!/usr/bin/env python3
"""
Wispr Local - Windows Version
Voice Transcription Tool using Whisper Turbo

Press Ctrl+Alt+Space to start/stop recording.
"""

import sys
import os
import threading
import time

# Windows-specific imports
try:
    import keyboard  # For global hotkeys on Windows
    import pyperclip  # For clipboard
except ImportError:
    print("Missing dependencies. Run: pip install keyboard pyperclip")
    sys.exit(1)

from transcriber import Transcriber
from recorder import Recorder

# Try to import pystray for system tray
try:
    import pystray
    from PIL import Image

    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False


class WisprWindows:
    def __init__(self):
        self.transcriber = None
        self.recorder = None
        self.is_recording = False
        self.model_ready = False
        self.running = True
        self.tray_icon = None

    def start(self):
        """Start the application"""
        print("Wispr Local (Windows)")
        print("=" * 40)

        # Initialize recorder
        self.recorder = Recorder()

        # Load model
        print("\nLoading Whisper model...")
        self.transcriber = Transcriber(on_ready_callback=self._on_model_ready)

        # Load in background
        model_thread = threading.Thread(target=self._load_model, daemon=True)
        model_thread.start()

        # Setup system tray
        if HAS_TRAY:
            self._setup_tray()

        # Wait for model
        model_thread.join()

        if not self.model_ready:
            print("Failed to load model!")
            return

        # Register hotkey
        print("\nRegistering hotkey: Ctrl+Alt+Space")
        keyboard.add_hotkey("ctrl+alt+space", self._on_hotkey)

        print("\nWispr is ready!")
        print("Press Ctrl+Alt+Space to start/stop recording.")
        print("Press Ctrl+C to quit.\n")

        # Keep running
        try:
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass

        self._shutdown()

    def _load_model(self):
        """Load the Whisper model"""
        try:
            self.transcriber.load_model()
        except Exception as e:
            print(f"Error loading model: {e}")

    def _on_model_ready(self):
        """Called when model is loaded"""
        self.model_ready = True
        print("Model loaded!")

    def _on_hotkey(self):
        """Handle hotkey press"""
        if not self.model_ready:
            print("Model not ready yet...")
            return

        if not self.is_recording:
            self._start_recording()
        else:
            self._stop_recording()

    def _start_recording(self):
        """Start recording"""
        print("Recording... (press Ctrl+Alt+Space to stop)")
        self.is_recording = True
        self.recorder.start()

    def _stop_recording(self):
        """Stop recording and transcribe"""
        print("Processing...")
        self.is_recording = False

        audio_file = self.recorder.stop()

        if audio_file:
            # Transcribe
            text = self.transcriber.transcribe(audio_file)

            if text:
                # Copy to clipboard
                try:
                    pyperclip.copy(text)
                    print(
                        f"Copied: {text[:50]}..."
                        if len(text) > 50
                        else f"Copied: {text}"
                    )

                    # Simulate Ctrl+V to paste
                    keyboard.press_and_release("ctrl+v")
                except Exception as e:
                    print(f"Clipboard error: {e}")
            else:
                print("No speech detected")

            # Cleanup
            try:
                os.remove(audio_file)
            except:
                pass
        else:
            print("No audio recorded")

    def _setup_tray(self):
        """Setup system tray icon"""
        try:
            icon_path = os.path.join(os.path.dirname(__file__), "icons", "wispr-48.png")
            if os.path.exists(icon_path):
                image = Image.open(icon_path)
            else:
                # Create simple icon
                image = Image.new("RGB", (48, 48), color="green")

            menu = pystray.Menu(
                pystray.MenuItem("Wispr Local", None, enabled=False),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Exit", self._on_tray_exit),
            )

            self.tray_icon = pystray.Icon("wispr", image, "Wispr Local", menu)

            # Run tray in background
            tray_thread = threading.Thread(target=self.tray_icon.run, daemon=True)
            tray_thread.start()
        except Exception as e:
            print(f"Tray icon error: {e}")

    def _on_tray_exit(self, icon, item):
        """Exit from tray"""
        self.running = False
        if self.tray_icon:
            self.tray_icon.stop()

    def _shutdown(self):
        """Clean shutdown"""
        print("\nShutting down...")
        keyboard.unhook_all()
        if self.tray_icon:
            self.tray_icon.stop()


def main():
    app = WisprWindows()
    app.start()


if __name__ == "__main__":
    main()
