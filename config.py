"""
Configuration for Wispr Local - Voice Transcription Tool
"""

from __future__ import annotations

import os

APP_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_MODEL_DIR = os.path.join(APP_DIR, "models", "deepdml-local")

# Model Configuration
# Priority:
# 1) WISPR_MODEL env var
# 2) bundled local model directory (if present)
# 3) Hugging Face model id (auto-download on first run)
MODEL_SIZE = os.environ.get(
    "WISPR_MODEL",
    LOCAL_MODEL_DIR if os.path.isdir(LOCAL_MODEL_DIR) else "deepdml/faster-whisper-large-v3-turbo-ct2",
)
# Device: "cuda" for GPU, "cpu" for CPU, "auto" to auto-detect
DEVICE = os.environ.get("WISPR_DEVICE", "auto")
COMPUTE_TYPE = os.environ.get("WISPR_COMPUTE_TYPE", "int8_float16")  # For GPU
COMPUTE_TYPE_CPU = os.environ.get("WISPR_COMPUTE_TYPE_CPU", "int8")  # For CPU fallback

# Audio Configuration
SAMPLE_RATE = 16000
CHANNELS = 1
DTYPE = "float32"

# Hotkey Configuration
# Primary hotkey uses Right Ctrl+Space so Super key stays free.
HOTKEY_MODIFIER = "KEY_RIGHTCTRL"
HOTKEY_KEY = "KEY_SPACE"
HOTKEY_SECONDARY_KEY = "KEY_PROG1"  # Acer Nitro key

# Alternative: Ctrl+Shift+R
# HOTKEY_MODIFIER = "KEY_LEFTCTRL"
# HOTKEY_MODIFIER2 = "KEY_LEFTSHIFT"
# HOTKEY_KEY = "KEY_R"

# Overlay Configuration
OVERLAY_WIDTH = 180
OVERLAY_HEIGHT = 45
OVERLAY_MARGIN_BOTTOM = 40  # Pixels from bottom for lower placement
OVERLAY_BG_COLOR = (0.1, 0.1, 0.1, 0.95)  # Dark background
OVERLAY_BAR_COLOR = (0.9, 0.9, 0.9, 1.0)  # Light bars
OVERLAY_BAR_COUNT = 5  # Reduced from 14 to 5
OVERLAY_BAR_WIDTH = 5
OVERLAY_BAR_GAP = 8
OVERLAY_BAR_MIN_HEIGHT = 6
OVERLAY_BAR_MAX_HEIGHT = 28
OVERLAY_CORNER_RADIUS = 22

# Transcription Configuration
BEAM_SIZE = 5
TRANSCRIBE_LANGUAGE = "en"  # Force English-only transcription
TRANSCRIBE_TASK = "transcribe"  # Do not translate; keep transcription behavior

# Output Configuration
# "type"  -> type text directly (recommended for harness/app compatibility)
# "paste" -> copy to clipboard and send Ctrl+V
# "smart" -> type for short text, paste for long text
OUTPUT_MODE = "paste"
SMART_PASTE_THRESHOLD = 600
# Paste strategy: "shift_insert", "ctrl_v", "middle_click"
PASTE_METHOD = "shift_insert"
# Ordered fallback methods if primary paste method fails
PASTE_METHOD_FALLBACKS = ["ctrl_v", "middle_click"]

# Temp file for audio
TEMP_AUDIO_FILE = "/tmp/wispr_recording.wav"
