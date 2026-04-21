import math
import os
import struct
import wave

from transcriber import Transcriber

TEST_WAV = "/tmp/wispr_test.wav"
EXISTING_WAV = "/tmp/wispr_recording.wav"
SAMPLE_RATE = 16000
DURATION_SECONDS = 2.0
FREQUENCY_HZ = 440.0
AMPLITUDE = 0.25


def generate_test_wav(path: str) -> str:
    n_samples = int(SAMPLE_RATE * DURATION_SECONDS)

    with wave.open(path, "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(SAMPLE_RATE)

        frames = bytearray()
        for i in range(n_samples):
            sample = AMPLITUDE * math.sin(2 * math.pi * FREQUENCY_HZ * (i / SAMPLE_RATE))
            sample_int = max(-32768, min(32767, int(sample * 32767)))
            frames.extend(struct.pack("<h", sample_int))

        wav_file.writeframes(frames)

    return path


def get_audio_file() -> str:
    if os.path.exists(EXISTING_WAV):
        print(f"Using existing audio: {EXISTING_WAV}")
        return EXISTING_WAV

    print(f"Generating test WAV: {TEST_WAV}")
    return generate_test_wav(TEST_WAV)


def main():
    audio_file = get_audio_file()
    transcriber = Transcriber()

    print("Loading transcriber...")
    loaded = transcriber.load_model()
    print(f"load_model() -> {loaded}")

    print(f"Transcribing: {audio_file}")
    result = transcriber.transcribe(audio_file=audio_file)

    print("\n=== TRANSCRIPTION RESULT ===")
    print(repr(result))


if __name__ == "__main__":
    main()
