"""Configuration constants for AirChord."""

# Camera Settings
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30

# MediaPipe Settings
MAX_HANDS = 2
MIN_DETECTION_CONFIDENCE = 0.5
MIN_TRACKING_CONFIDENCE = 0.5

# Gesture Thresholds
TILT_THRESHOLD_DEGREES = 25.0
SMOOTHING_WINDOW_SIZE = 3       # Smaller = faster response, more reactive
MAJORITY_VOTE_THRESHOLD = 0.5   # 50% agreement

# MIDI Settings
DEFAULT_OCTAVE = 3              # Middle-lower octave for warm tone
MIDI_VOLUME_MAX = 127

# Arpeggio Settings
ARPEGGIO_BPM = 110              # Slightly slower for warmth
ARPEGGIO_SUBDIVISION = 8        # 8th notes
