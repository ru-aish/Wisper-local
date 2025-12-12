"""
Whisper Model Transcriber
Handles model loading and audio transcription
"""

import time
import os
from faster_whisper import WhisperModel
from config import (
    MODEL_SIZE,
    DEVICE,
    COMPUTE_TYPE,
    COMPUTE_TYPE_CPU,
    BEAM_SIZE,
    TEMP_AUDIO_FILE,
)


class Transcriber:
    def __init__(self, on_ready_callback=None):
        self.model = None
        self.on_ready_callback = on_ready_callback
        self.device_used = None

    def load_model(self):
        """Load the Whisper model into VRAM/RAM"""
        print(f"Loading model: {MODEL_SIZE}")
        print("Please wait... (this may take a moment)")

        load_start = time.time()

        device = DEVICE
        compute_type = COMPUTE_TYPE

        # Auto-detect device
        if device == "auto":
            try:
                import ctranslate2

                if ctranslate2.get_cuda_device_count() > 0:
                    device = "cuda"
                    compute_type = COMPUTE_TYPE
                else:
                    device = "cpu"
                    compute_type = COMPUTE_TYPE_CPU
            except:
                device = "cpu"
                compute_type = COMPUTE_TYPE_CPU

        # Try to load on specified device, fall back to CPU if it fails
        try:
            print(f"Trying to load on {device}...")
            self.model = WhisperModel(
                MODEL_SIZE, device=device, compute_type=compute_type
            )
            self.device_used = device
        except Exception as e:
            if device != "cpu":
                print(f"Failed to load on {device}: {e}")
                print("Falling back to CPU...")
                device = "cpu"
                compute_type = COMPUTE_TYPE_CPU
                self.model = WhisperModel(
                    MODEL_SIZE, device=device, compute_type=compute_type
                )
                self.device_used = device
            else:
                raise

        load_end = time.time()

        print(
            f"Model loaded on {self.device_used.upper()} in {load_end - load_start:.2f}s"
        )
        print("Ready! Press Win+Space to start recording.")

        # Notify that model is ready
        if self.on_ready_callback:
            self.on_ready_callback()

        return True

    def transcribe(self, audio_file=None):
        """
        Transcribe audio file and return text
        Returns empty string if no speech detected or on error
        """
        if self.model is None:
            print("Error: Model not loaded!")
            return ""

        audio_path = audio_file or TEMP_AUDIO_FILE

        if not os.path.exists(audio_path):
            print(f"Error: Audio file not found: {audio_path}")
            return ""

        try:
            transcribe_start = time.time()

            segments, info = self.model.transcribe(audio_path, beam_size=BEAM_SIZE)

            full_text = ""
            for segment in segments:
                full_text += segment.text

            transcribe_end = time.time()
            processing_time = transcribe_end - transcribe_start

            text = full_text.strip()

            # Log info (optional, can be removed for silent operation)
            if text:
                print(
                    f"Transcribed ({info.language}, {processing_time:.2f}s): {text[:50]}..."
                )
            else:
                print(f"No speech detected ({processing_time:.2f}s)")

            return text

        except Exception as e:
            print(f"Transcription error: {e}")
            return ""

    def is_ready(self):
        """Check if model is loaded and ready"""
        return self.model is not None


# Singleton instance for global access
_transcriber_instance = None


def get_transcriber():
    global _transcriber_instance
    if _transcriber_instance is None:
        _transcriber_instance = Transcriber()
    return _transcriber_instance
