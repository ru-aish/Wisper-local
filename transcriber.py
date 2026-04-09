"""
AssemblyAI Transcriber
Handles model initialization and audio transcription using AssemblyAI's direct API
"""

import os
import time
import assemblyai as aai
from config import TEMP_AUDIO_FILE


ASSEMBLYAI_API_KEY = os.getenv("ASSEMBLYAI_API_KEY", "dace7f292e264e1b924ad80d22024ac5")


class Transcriber:
    def __init__(self, on_ready_callback=None):
        self.transcriber = None
        self.on_ready_callback = on_ready_callback

    def load_model(self):
        """Initialize AssemblyAI client"""
        print("Initializing AssemblyAI transcriber...")
        load_start = time.time()

        try:
            aai.settings.api_key = ASSEMBLYAI_API_KEY
            self.transcriber = aai.Transcriber()
        except Exception as e:
            print(f"Failed to initialize AssemblyAI client: {e}")
            self.transcriber = None
            return False

        load_end = time.time()
        print(f"AssemblyAI ready in {load_end - load_start:.2f}s")
        print("Ready! Press Win+Space to start recording.")

        if self.on_ready_callback:
            self.on_ready_callback()

        return True

    def transcribe(self, audio_file=None):
        """
        Transcribe audio file and return text.
        Returns empty string if no speech detected or on error.
        """
        if self.transcriber is None:
            print("Error: Transcriber not initialized!")
            return ""

        audio_path = audio_file or TEMP_AUDIO_FILE

        if not os.path.exists(audio_path):
            print(f"Error: Audio file not found: {audio_path}")
            return ""

        try:
            transcribe_start = time.time()
            config = aai.TranscriptionConfig(speech_models=["universal-2"])
            transcript = self.transcriber.transcribe(audio_path, config=config)
            transcribe_end = time.time()
            processing_time = transcribe_end - transcribe_start

            if transcript.status == aai.TranscriptStatus.error:
                print(f"Transcription error: {transcript.error}")
                return ""

            text = (transcript.text or "").strip()

            if text:
                print(f"Transcribed ({processing_time:.2f}s): {text[:50]}...")
            else:
                print(f"No speech detected ({processing_time:.2f}s)")

            return text

        except Exception as e:
            print(f"Transcription error: {e}")
            return ""

    def is_ready(self):
        """Check if transcriber is initialized and ready"""
        return self.transcriber is not None


# Singleton instance for global access
_transcriber_instance = None


def get_transcriber():
    global _transcriber_instance
    if _transcriber_instance is None:
        _transcriber_instance = Transcriber()
    return _transcriber_instance
