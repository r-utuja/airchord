"""Pitch Detector — Real-time vocal pitch detection for auto-chord mode.

Listens to the microphone, detects the singer's pitch using
autocorrelation, and suggests chords based on music theory.

Theory behind chord suggestions:
  1. Detect the sung note's pitch class (C, D, E, etc.)
  2. Track recent pitches to determine the key/scale
  3. Map the current note to a scale degree
  4. Suggest the diatonic chord for that degree

Scale degree → chord quality (Major key):
  I   = Major     iv  = minor
  ii  = minor     V   = Major
  iii = minor     vi  = minor
  IV  = Major     vii = dim

Scale degree → chord quality (Minor key):
  i   = minor     iv  = minor
  ii  = dim       v   = minor (or V = Major for harmonic minor)
  III = Major     VI  = Major
  iv  = minor     VII = Major
"""

import threading
import numpy as np
import sounddevice as sd

from chord_ml_model import ChordProgressionML

import time
from collections import deque

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Scale templates (as sets of semitone offsets from root)
MAJOR_SCALE = {0, 2, 4, 5, 7, 9, 11}
MINOR_SCALE = {0, 2, 3, 5, 7, 8, 10}


class PitchDetector:
    """Real-time pitch detection from microphone input with ML Chord Progression & Tempo Tracking."""

    def __init__(self, sample_rate=44100, block_size=4096):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.running = False
        self.ml_engine = ChordProgressionML()

        # Detection state
        self._lock = threading.Lock()
        self._current_freq = 0.0
        self._current_note = ""
        self._current_midi = 0
        self._confidence = 0.0

        # Pitch median smoothing buffer (fast response)
        self._pitch_history = deque(maxlen=2)

        # Vocal onset tempo tracking
        self._last_onset_time = 0.0
        self._onset_intervals = deque(maxlen=8)
        self._detected_bpm = 110

        # Key detection: histogram of pitch classes over recent time
        self._pitch_histogram = np.zeros(12, dtype=np.float64)
        self._detected_key = ""
        self._detected_scale = "Major"
        self._suggested_chord = ("", "")  # (root, quality)

        self._stream = None

    def start(self):
        """Start listening to the microphone."""
        if self.running:
            return
        self.running = True
        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=1,
                callback=self._audio_callback,
                blocksize=self.block_size,
                dtype="float32",
            )
            self._stream.start()
        except Exception as e:
            print(f"[PitchDetector] Could not open microphone: {e}")
            self.running = False

    def stop(self):
        """Stop listening."""
        self.running = False
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def _audio_callback(self, indata, frames, time_info, status):
        """Process microphone input and detect pitch."""
        if not self.running:
            return

        audio = indata[:, 0].astype(np.float64)

        # Check if there's enough signal (voice present)
        rms = np.sqrt(np.mean(audio ** 2))
        if rms < 0.015:  # Silence threshold
            with self._lock:
                self._confidence = 0.0
            return

        # Pitch detection using autocorrelation
        freq, confidence = self._autocorrelate(audio)

        if confidence < 0.6 or freq < 60 or freq > 1200:
            with self._lock:
                self._confidence = 0.0
            return

        # Vocal onset tempo calculation
        now = time.time()
        if rms > 0.03 and (now - self._last_onset_time) > 0.28:
            if self._last_onset_time > 0:
                interval = now - self._last_onset_time
                if 0.3 <= interval <= 1.5:  # 40 to 200 BPM range
                    self._onset_intervals.append(interval)
                    avg_interval = float(np.median(self._onset_intervals))
                    bpm_calc = int(round(60.0 / avg_interval))
                    self._detected_bpm = max(60, min(180, bpm_calc))
            self._last_onset_time = now

        # Median filtering across last 2 pitch readings to eliminate vocal vibrato jitter
        self._pitch_history.append(freq)
        smooth_freq = float(np.median(self._pitch_history))

        # Convert frequency to MIDI note and note name
        midi = 69 + 12 * np.log2(smooth_freq / 440.0)
        midi_rounded = int(round(midi))
        pitch_class = midi_rounded % 12
        note_name = NOTE_NAMES[pitch_class]

        # Update pitch histogram for key detection (decay old values)
        self._pitch_histogram *= 0.50
        self._pitch_histogram[pitch_class] += 1.0

        # Detect key from histogram
        key_root, scale_type = self._detect_key()

        # Suggest chord based on current note and detected key
        root, quality = self._suggest_chord(pitch_class, key_root, scale_type)

        with self._lock:
            self._current_freq = smooth_freq
            self._current_note = note_name
            self._current_midi = midi_rounded
            self._confidence = confidence
            self._detected_key = NOTE_NAMES[key_root] if key_root >= 0 else ""
            self._detected_scale = scale_type
            self._suggested_chord = (root, quality)

    def get_state(self):
        """Return current detection state as a dict."""
        with self._lock:
            return {
                "freq": self._current_freq,
                "note": self._current_note,
                "midi": self._current_midi,
                "confidence": self._confidence,
                "key": self._detected_key,
                "scale": self._detected_scale,
                "chord_root": self._suggested_chord[0],
                "chord_quality": self._suggested_chord[1],
                "bpm": self._detected_bpm,
            }

    def _autocorrelate(self, audio):
        """YIN-inspired autocorrelation pitch detection."""
        n = len(audio)
        # Windowing
        audio = audio * np.hanning(n)

        # Autocorrelation via FFT (much faster than naive)
        fft = np.fft.rfft(audio, n=2 * n)
        acf = np.fft.irfft(fft * np.conj(fft))[:n]

        # Normalize
        acf /= acf[0] + 1e-10

        # Find first peak after the first zero crossing
        # Minimum lag = ~60 Hz, Maximum lag = ~1200 Hz
        min_lag = int(self.sample_rate / 1200)
        max_lag = int(self.sample_rate / 60)
        max_lag = min(max_lag, n - 1)

        if min_lag >= max_lag:
            return 0.0, 0.0

        # Difference function (like YIN)
        d = 1.0 - acf[min_lag:max_lag]

        # Find the first dip below threshold
        threshold = 0.1
        best_lag = min_lag
        best_val = 1.0

        for i in range(len(d) - 1):
            if d[i] < threshold and d[i] < d[i + 1]:
                best_lag = i + min_lag
                best_val = d[i]
                break
        else:
            # Fallback: find absolute minimum
            idx = np.argmin(d)
            best_lag = idx + min_lag
            best_val = d[idx]

        if best_val > 0.5:
            return 0.0, 0.0

        freq = self.sample_rate / best_lag
        confidence = 1.0 - best_val

        return freq, confidence

    def _detect_key(self):
        """Determine the most likely key from the pitch histogram.

        Tests all 12 possible roots against both major and minor
        scale templates.  The root with the highest correlation wins.
        """
        best_score = -1
        best_root = 0
        best_scale = "Major"

        for root in range(12):
            for scale_name, template in [("Major", MAJOR_SCALE), ("Minor", MINOR_SCALE)]:
                score = 0.0
                for offset in template:
                    score += self._pitch_histogram[(root + offset) % 12]
                if score > best_score:
                    best_score = score
                    best_root = root
                    best_scale = scale_name

        return best_root, best_scale

    def _suggest_chord(self, pitch_class, key_root, scale_type):
        """Suggest a chord for the current sung note using the ML progression engine."""
        if key_root < 0:
            return NOTE_NAMES[pitch_class], "Major"

        return self.ml_engine.predict_next_chord(pitch_class, key_root, scale_type)
