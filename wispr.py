#!/usr/bin/env python3
"""
Wispr Local - Voice Transcription Tool
A local alternative to Wispr Flow using Whisper Turbo

Press RightCtrl+Space (or Nitro key) to start/stop recording.
Transcription is automatically copied to clipboard and pasted at cursor.
"""

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

import sys
import os
import threading
import subprocess
import signal
from datetime import datetime

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from transcriber import Transcriber
from recorder import Recorder
from clipboard import copy_and_paste, check_dependencies, get_session_type
from hotkey import HotkeyListener, check_input_permissions
from overlay import OverlayController

# Status file for tray communication
STATUS_FILE = os.path.expanduser("~/.local/share/wispr/status")
WISPR_DIR = os.path.dirname(os.path.abspath(__file__))
FAILED_DIR = os.path.expanduser("~/.local/share/wispr/failed_recordings")


def write_status(status):
    """Write status to file for tray process to read"""
    try:
        os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
        with open(STATUS_FILE, "w") as f:
            f.write(status)
    except:
        pass


class WisprApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="com.local.wispr")

        self.transcriber = None
        self.recorder = None
        self.hotkey_listener = None
        self.overlay = None
        self.tray_process = None

        self.is_recording = False
        self.model_ready = False
        self.last_failed_recording = None

    def do_activate(self):
        """Called when the application is activated"""
        # Check dependencies first
        if not self._check_dependencies():
            self.quit()
            return

        # Start tray process (separate GTK3 process)
        self._start_tray_process()
        write_status("loading")

        # Initialize components
        self.recorder = Recorder()
        self.overlay = OverlayController(
            amplitude_callback=self.recorder.get_amplitude,
            click_callback=self._on_overlay_click,
        )
        self.overlay.init_in_main_thread()

        # Load model in background thread
        self.transcriber = Transcriber(on_ready_callback=self._on_model_ready)
        threading.Thread(target=self._load_model, daemon=True).start()

        # Keep the application running
        self.hold()

    def _start_tray_process(self):
        """Start the tray icon as a separate process"""
        tray_script = os.path.join(WISPR_DIR, "tray_process.py")
        if os.path.exists(tray_script):
            try:
                # Use system python to avoid venv GTK issues
                self.tray_process = subprocess.Popen(
                    ["/usr/bin/python3", tray_script],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                print("System tray started")
            except Exception as e:
                print(f"Failed to start tray: {e}")

    def _check_dependencies(self):
        """Check all required dependencies"""
        print("Checking dependencies...")

        # Check input permissions
        if not check_input_permissions():
            print("\nError: No permission to read input devices!")
            print("Please add your user to the 'input' group:")
            print("  sudo usermod -aG input $USER")
            print("Then log out and log back in.")
            return False

        # Check clipboard tools
        missing = check_dependencies()
        if missing:
            session = get_session_type()
            print(f"\nError: Missing required tools for {session}:")
            for tool in missing:
                print(f"  - {tool}")
            print("\nPlease install them and try again.")
            return False

        print("All dependencies OK!")
        return True

    def _load_model(self):
        """Load the Whisper model (runs in background thread)"""
        try:
            self.transcriber.load_model()
        except Exception as e:
            print(f"Error loading model: {e}")
            import traceback

            traceback.print_exc()
            write_status("error")
            try:
                subprocess.run(
                    [
                        "notify-send",
                        "Wispr",
                        "Model load failed. Run: wispr log",
                        "-t",
                        "5000",
                        "-u",
                        "critical",
                    ],
                    capture_output=True,
                )
            except:
                pass
            GLib.idle_add(self.quit)

    def _on_model_ready(self):
        """Called when model is loaded and ready"""
        self.model_ready = True
        write_status("ready")

        # Show notification that we're ready
        GLib.idle_add(self._show_ready_notification)

        # Start hotkey listener
        GLib.idle_add(self._start_hotkey_listener)

    def _show_ready_notification(self):
        """Show a notification that the app is ready"""
        try:
            subprocess.run(
                [
                    "notify-send",
                    "Wispr",
                    "Ready! Press RightCtrl+Space to record.",
                    "-t",
                    "3000",
                    "-u",
                    "low",
                ],
                capture_output=True,
            )
        except:
            pass
        return False

    def _start_hotkey_listener(self):
        """Start the global hotkey listener"""
        self.hotkey_listener = HotkeyListener(callback=self._on_hotkey)

        if not self.hotkey_listener.start():
            print("Failed to start hotkey listener!")
            self.quit()
            return False

        print("\nWispr Local is running!")
        print("Press RightCtrl+Space (or Nitro key) to start/stop recording.")
        print("Right-click tray icon to Exit.\n")

        return False

    def _on_hotkey(self):
        """Called when hotkey is pressed"""
        if not self.model_ready:
            print("Model not ready yet, please wait...")
            return

        # Use GLib.idle_add to run in main thread
        GLib.idle_add(self._toggle_recording)

    def _toggle_recording(self):
        """Toggle recording on/off"""
        if not self.is_recording:
            self._start_recording()
        else:
            self._stop_recording()
        return False

    def _start_recording(self):
        """Start recording audio"""
        if self.is_recording:
            return
        print("Recording started...")
        self.is_recording = True
        self.recorder.start()
        self.overlay.show()
        write_status("recording")

    def _stop_recording(self):
        """Stop recording and transcribe"""
        if not self.is_recording:
            return
        print("Recording stopped, transcribing...")
        self.is_recording = False
        self.overlay.hide()
        write_status("transcribing")

        # Stop recording
        audio_file = self.recorder.stop()

        if audio_file:
            # Transcribe in background thread to not block UI
            threading.Thread(
                target=self._transcribe_and_paste, args=(audio_file,), daemon=True
            ).start()
        else:
            print("No audio recorded")
            copy_and_paste("")
            write_status("ready")

    def _on_overlay_click(self):
        """Stop recording when user clicks the wavebar overlay."""
        if self.is_recording:
            self._stop_recording()

    def _transcribe_and_paste(self, audio_file):
        """Transcribe audio and paste result (runs in background thread)"""
        text = self.transcriber.finalize_transcription(audio_file)

        # If still failed, do one explicit retry using the saved recording
        if self.transcriber.last_status == "error":
            print("Retrying transcription once from saved recording...")
            retry_text = self.transcriber.retry_from_file(audio_file)
            if retry_text:
                text = retry_text

        # If transcription failed, keep recording for manual retry/debug
        keep_file = self.transcriber.last_status == "error"
        if keep_file and audio_file and os.path.exists(audio_file):
            saved_path = self._persist_failed_recording(audio_file)
            self.last_failed_recording = saved_path
            if saved_path:
                print(f"Saved failed recording for retry: {saved_path}")

        # Copy and paste on main thread
        GLib.idle_add(self._paste_result, text)

        # Cleanup temp file only when not needed for retry
        if not keep_file:
            try:
                if os.path.exists(audio_file):
                    os.remove(audio_file)
            except:
                pass


    def _persist_failed_recording(self, audio_file):
        """Keep failed recordings so user can retry later."""
        try:
            os.makedirs(FAILED_DIR, exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d-%H%M%S")
            dest = os.path.join(FAILED_DIR, f"failed-{ts}.wav")
            os.replace(audio_file, dest)
            return dest
        except Exception as e:
            print(f"Could not persist failed recording: {e}")
            return None

    def _paste_result(self, text):
        """Paste the transcription result"""
        if copy_and_paste(text):
            if text:
                print(
                    f"Pasted: {text[:50]}..." if len(text) > 50 else f"Pasted: {text}"
                )
            else:
                print("No speech detected (empty clipboard)")
        else:
            print("Failed to paste text")

        if self.transcriber.last_status == "error" and self.last_failed_recording:
            print(
                "Transcription failed. Retry source saved at: "
                f"{self.last_failed_recording}"
            )

        write_status("ready")
        return False

    def do_shutdown(self):
        """Called when the application is shutting down"""
        print("\nShutting down...")

        if self.hotkey_listener:
            self.hotkey_listener.stop()

        if self.recorder and self.recorder.is_active():
            self.recorder.stop()

        # Kill tray process
        if self.tray_process:
            try:
                self.tray_process.terminate()
            except:
                pass

        # Remove status and PID files
        for f in [STATUS_FILE, os.path.expanduser("~/.local/share/wispr/wispr.pid")]:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except:
                pass

        Gtk.Application.do_shutdown(self)


def main():
    # Handle Ctrl+C gracefully
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    app = WisprApp()
    return app.run(None)


if __name__ == "__main__":
    sys.exit(main())
