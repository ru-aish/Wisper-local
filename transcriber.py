"""
Local Whisper Transcriber (faster-whisper)
Uses an already-downloaded local model for low-latency offline transcription.
"""

import os
import time

from faster_whisper import WhisperModel

from config import (
    MODEL_SIZE,
    DEVICE,
    COMPUTE_TYPE,
    COMPUTE_TYPE_CPU,
    BEAM_SIZE,
    TRANSCRIBE_LANGUAGE,
    TRANSCRIBE_TASK,
    TEMP_AUDIO_FILE,
)


class Transcriber:
    def __init__(self, on_ready_callback=None):
        self.model = None
        self.on_ready_callback = on_ready_callback

        # Unified status for caller
        self.last_status = "idle"  # idle|ok|no_speech|error
        self.last_error = ""

    def _resolve_device_and_compute(self):
        """Resolve runtime device/compute settings with robust fallback."""
        device = DEVICE
        if device not in ("auto", "cuda", "cpu"):
            device = "auto"

        if device == "auto":
            # Let faster-whisper decide (prefers CUDA when available)
            runtime_device = "auto"
            runtime_compute = COMPUTE_TYPE
        elif device == "cuda":
            runtime_device = "cuda"
            runtime_compute = COMPUTE_TYPE
        else:
            runtime_device = "cpu"
            runtime_compute = COMPUTE_TYPE_CPU

        return runtime_device, runtime_compute

    def load_model(self):
        """Initialize local faster-whisper model."""
        print("Initializing local Whisper transcriber...")
        load_start = time.time()

        runtime_device, runtime_compute = self._resolve_device_and_compute()

        try:
            self.model = WhisperModel(
                MODEL_SIZE,
                device=runtime_device,
                compute_type=runtime_compute,
            )
        except Exception as e:
            # CPU fallback if CUDA/auto path fails
            print(f"Primary model init failed ({e}), retrying on CPU...")
            try:
                self.model = WhisperModel(
                    MODEL_SIZE,
                    device="cpu",
                    compute_type=COMPUTE_TYPE_CPU,
                )
            except Exception as e2:
                self.last_status = "error"
                self.last_error = str(e2)
                print(f"Failed to initialize local Whisper model: {e2}")
                self.model = None
                return False

        load_end = time.time()
        print(f"Local Whisper ready in {load_end - load_start:.2f}s")
        print("Ready! Press RightCtrl+Space to start recording.")

        if self.on_ready_callback:
            self.on_ready_callback()

        return True

    # Compatibility stubs (streaming disabled in local-file mode)
    def start_streaming(self):
        return False

    def stream_audio_chunk(self, _pcm_s16le_bytes):
        return

    def stop_streaming(self):
        return ""

    def finalize_transcription(self, audio_file=None):
        """Primary transcription path for local model."""
        return self._transcribe_file(audio_file)

    def retry_from_file(self, audio_file):
        """Retry transcription using kept recording file."""
        return self._transcribe_file(audio_file)

    def _transcribe_file(self, audio_file=None):
        """Transcribe a wav file locally with faster-whisper."""
        if self.model is None:
            self.last_status = "error"
            self.last_error = "Model not initialized"
            print("Error: Model not initialized")
            return ""

        audio_path = audio_file or TEMP_AUDIO_FILE
        if not os.path.exists(audio_path):
            self.last_status = "error"
            self.last_error = f"Audio file not found: {audio_path}"
            print(self.last_error)
            return ""

        try:
            t0 = time.time()
            segments, _info = self.model.transcribe(
                audio_path,
                beam_size=BEAM_SIZE,
                language=TRANSCRIBE_LANGUAGE,
                task=TRANSCRIBE_TASK,
                vad_filter=True,
            )

            parts = []
            for seg in segments:
                if seg.text:
                    parts.append(seg.text.strip())

            text = " ".join([p for p in parts if p]).strip()
            dt = time.time() - t0

            if text:
                self.last_status = "ok"
                self.last_error = ""
                print(f"Transcribed locally ({dt:.2f}s): {text[:50]}...")
            else:
                self.last_status = "no_speech"
                self.last_error = ""
                print(f"No speech detected ({dt:.2f}s)")

            return text

        except Exception as e:
            self.last_status = "error"
            self.last_error = str(e)
            print(f"Local transcription error: {e}")
            return ""

    def is_ready(self):
        return self.model is not None


# Singleton instance for global access
_transcriber_instance = None


def get_transcriber():
    global _transcriber_instance
    if _transcriber_instance is None:
        _transcriber_instance = Transcriber()
    return _transcriber_instance
