"""
Configuration for Wispr Local - Voice Transcription Tool
"""

# Model Configuration
MODEL_SIZE = "deepdml/faster-whisper-large-v3-turbo-ct2"
# Device: "cuda" for GPU, "cpu" for CPU, "auto" to auto-detect
DEVICE = "auto"
COMPUTE_TYPE = "int8_float16"  # For GPU
COMPUTE_TYPE_CPU = "int8"  # For CPU fallback

# Audio Configuration
SAMPLE_RATE = 16000
CHANNELS = 1
DTYPE = "float32"

# Hotkey Configuration
# Using evdev key codes - Super_L (Windows key) + Space
HOTKEY_MODIFIER = "KEY_LEFTMETA"  # Windows/Super key
HOTKEY_KEY = "KEY_SPACE"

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

# Temp file for audio
TEMP_AUDIO_FILE = "/tmp/wispr_recording.wav"
