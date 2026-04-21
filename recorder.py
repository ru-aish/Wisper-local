"""
Audio Recorder
Handles microphone recording with real-time amplitude data for visualization.
Can optionally stream PCM chunks to a live STT consumer while recording.
"""

import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write
import threading
import queue
from config import SAMPLE_RATE, CHANNELS, DTYPE, TEMP_AUDIO_FILE


class Recorder:
    def __init__(self):
        self.is_recording = False
        self.audio_frames = []
        self.stream = None
        self.amplitude_queue = queue.Queue()
        self._lock = threading.Lock()
        self._stream_chunk_callback = None

    def _audio_callback(self, indata, frames, time_info, status):
        """Callback for audio stream - captures audio and calculates amplitude"""
        if status:
            print(f"Audio status: {status}")

        if self.is_recording:
            # Store audio data for saved file (retry/fallback path)
            chunk = indata.copy()
            self.audio_frames.append(chunk)

            # Feed realtime STT if callback provided (PCM16 little-endian)
            if self._stream_chunk_callback is not None:
                try:
                    pcm16 = (np.clip(chunk, -1.0, 1.0) * 32767).astype(np.int16)
                    self._stream_chunk_callback(pcm16.tobytes())
                except Exception:
                    pass

            # Calculate RMS amplitude for visualization
            amplitude = np.sqrt(np.mean(indata**2))

            # Normalize to 0-1 range (adjust multiplier based on mic sensitivity)
            normalized = min(1.0, amplitude * 10)

            try:
                self.amplitude_queue.put_nowait(normalized)
            except queue.Full:
                pass  # Skip if queue is full

    def start(self, stream_chunk_callback=None):
        """Start recording audio."""
        with self._lock:
            if self.is_recording:
                return False

            self.audio_frames = []
            self._stream_chunk_callback = stream_chunk_callback

            # Clear amplitude queue
            while not self.amplitude_queue.empty():
                try:
                    self.amplitude_queue.get_nowait()
                except queue.Empty:
                    break

            self.is_recording = True

            self.stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=CHANNELS,
                dtype=DTYPE,
                callback=self._audio_callback,
                blocksize=1024,  # Smaller blocks for more responsive visualization
            )
            self.stream.start()

            return True

    def stop(self):
        """Stop recording and save audio to file"""
        with self._lock:
            if not self.is_recording:
                return None

            self.is_recording = False

            if self.stream:
                self.stream.stop()
                self.stream.close()
                self.stream = None

            self._stream_chunk_callback = None

            if not self.audio_frames:
                print("No audio recorded!")
                return None

            # Combine all audio frames
            audio_data = np.concatenate(self.audio_frames, axis=0)
            duration = len(audio_data) / SAMPLE_RATE

            print(f"Recording stopped. Duration: {duration:.2f}s")

            # Save to temp file
            audio_int16 = (audio_data * 32767).astype(np.int16)
            write(TEMP_AUDIO_FILE, SAMPLE_RATE, audio_int16)

            return TEMP_AUDIO_FILE

    def get_amplitude(self):
        """Get the latest amplitude value for visualization"""
        try:
            # Get latest value, discard older ones
            amplitude = 0.0
            while not self.amplitude_queue.empty():
                amplitude = self.amplitude_queue.get_nowait()
            return amplitude
        except queue.Empty:
            return 0.0

    def is_active(self):
        """Check if currently recording"""
        return self.is_recording


# Singleton instance
_recorder_instance = None


def get_recorder():
    global _recorder_instance
    if _recorder_instance is None:
        _recorder_instance = Recorder()
    return _recorder_instance
