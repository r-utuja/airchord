"""AirChord Audio Engine — Clean Grand Piano Synthesiser.

Generates a warm, clean grand piano tone using minimal additive
synthesis with proper gain staging to prevent distortion.

Key features:
  • Only fundamental + gentle 2nd harmonic (no harsh upper partials)
  • Exponential decay envelope (natural piano hammer behaviour)
  • Dynamic Sustain ON/OFF toggle
  • Equalised volume for block chords and arpeggios
  • Instant (0ms delay) arpeggio trigger on chord change
  • Single-pass completion: arpeggios finish their current phrase when hand is removed
  • Dynamic master volume control
  • Thread-safe state management with locks
"""

import threading
import math
import numpy as np
import sounddevice as sd
from PyQt6.QtCore import QObject, QTimer, Qt
import config


class AudioEngine(QObject):
    """Real-time grand piano accompaniment engine."""

    def __init__(self):
        super().__init__()
        self.sample_rate = 44100
        self.block_size = 2048

        # Transposition, Volume & Sustain
        self.transpose_semitones = 0
        self.volume = getattr(config, "MIDI_VOLUME_MAX", 127) / 127.0
        self.sustain_enabled = True  # Sustain pedal state

        # Thread-safe state
        self._lock = threading.Lock()
        self._voices = {}       # key -> voice_data (pad/chord notes)
        self._arp_voices = {}   # uid -> voice_data (arpeggio notes)

        # Arpeggiator
        self.arp_sequence = []
        self.arp_index = 0
        self.arp_pattern = "Off"  # Default OFF for clean piano
        self.holding_gesture = False
        self._arp_uid = 0

        bpm = getattr(config, "ARPEGGIO_BPM", 110)
        subdiv = getattr(config, "ARPEGGIO_SUBDIVISION", 8)
        ms_per_beat = 60_000 / bpm
        self.arp_interval = int(ms_per_beat / (subdiv / 4))

        self.arp_timer = QTimer()
        self.arp_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.arp_timer.timeout.connect(self._arp_tick)

        # Pre-compute time array for the block size
        self._t_block = np.arange(self.block_size, dtype=np.float64) / self.sample_rate

        # Start audio output
        self.stream = sd.OutputStream(
            samplerate=self.sample_rate,
            channels=2,
            callback=self._audio_callback,
            blocksize=self.block_size,
            dtype="float32",
            latency="low",
        )
        self.stream.start()

    @staticmethod
    def _midi_to_freq(midi_note):
        return 440.0 * (2.0 ** ((midi_note - 69) / 12.0))

    def _make_voice(self, midi_note):
        freq = self._midi_to_freq(midi_note)
        return {
            "freq": freq,
            "phase": 0.0,
            "env": 0.0,          # Start at 0 and ramp up to 1.0 in 5ms to prevent pops
            "attacking": True,
            "releasing": False,
        }

    # ── Audio callback (runs in C thread) ─────────────────────────────

    def _audio_callback(self, outdata, frames, time_info, status):
        t = self._t_block[:frames]
        buf = np.zeros((frames, 2), dtype=np.float64)
        block_s = frames / self.sample_rate

        # Snapshot under lock
        with self._lock:
            voices_snap = {k: dict(v) for k, v in self._voices.items()}
            arp_snap = {k: dict(v) for k, v in self._arp_voices.items()}

        total_voices = len(voices_snap) + len(arp_snap)
        voice_gain = min(1.0, 1.8 / max(total_voices, 1))

        dead_v = []
        dead_a = []

        # ── Chord voices ──────────────────────────────────────────────
        for key, v in voices_snap.items():
            wave, new_phase = self._grand_piano_tone(v["freq"], v["phase"], t, block_s)

            if v.get("attacking", False):
                v["env"] += block_s / 0.005  # 5ms attack
                if v["env"] >= 1.0:
                    v["env"] = 1.0
                    v["attacking"] = False
            elif v.get("releasing", False):
                v["env"] *= math.exp(-20.0 * block_s)
            else:
                if self.sustain_enabled:
                    # Sustain ON: decay to warm sustain level (0.25) while held
                    v["env"] = 0.25 + (v["env"] - 0.25) * math.exp(-2.0 * block_s)
                else:
                    # Sustain OFF: natural short release (decays quickly to 0)
                    v["env"] *= math.exp(-6.0 * block_s)

            if v["env"] < 0.005:
                dead_v.append(key)
                continue

            env_arr = np.linspace(v.get("env_prev", 0.0), v["env"], frames, dtype=np.float64)
            sample = wave * env_arr * voice_gain * 0.45

            buf[:, 0] += sample
            buf[:, 1] += sample
            v["phase"] = new_phase
            v["env_prev"] = v["env"]

        # ── Arp voices ────────────────────────────────────────────────
        for uid, v in arp_snap.items():
            wave, new_phase = self._grand_piano_tone(v["freq"], v["phase"], t, block_s)

            if v.get("attacking", False):
                v["env"] += block_s / 0.005
                if v["env"] >= 1.0:
                    v["env"] = 1.0
                    v["attacking"] = False
            elif v.get("releasing", False):
                v["env"] *= math.exp(-20.0 * block_s)
            else:
                v["env"] *= math.exp(-2.0 * block_s)

            if v["env"] < 0.005:
                dead_a.append(uid)
                continue

            env_arr = np.linspace(v.get("env_prev", 0.0), v["env"], frames, dtype=np.float64)
            sample = wave * env_arr * voice_gain * 1.5

            pan = v.get("pan", 0.5)
            buf[:, 0] += sample * (1.0 - pan)
            buf[:, 1] += sample * pan
            v["phase"] = new_phase
            v["env_prev"] = v["env"]

        # Commit back under lock
        with self._lock:
            for k in dead_v:
                self._voices.pop(k, None)
            for k in dead_a:
                self._arp_voices.pop(k, None)
            for k, v in voices_snap.items():
                if k in self._voices:
                    self._voices[k]["env"] = v["env"]
                    self._voices[k]["phase"] = v["phase"]
                    self._voices[k]["attacking"] = v.get("attacking", False)
                    self._voices[k]["env_prev"] = v["env"]
            for k, v in arp_snap.items():
                if k in self._arp_voices:
                    self._arp_voices[k]["env"] = v["env"]
                    self._arp_voices[k]["phase"] = v["phase"]
                    self._arp_voices[k]["attacking"] = v.get("attacking", False)
                    self._arp_voices[k]["env_prev"] = v["env"]

        # Master volume + smooth analog-style tanh soft-knee compressor
        buf *= self.volume
        buf = np.tanh(buf * 0.75)

        outdata[:] = buf.astype(np.float32)

    # ── Grand piano tone ──────────────────────────────────────────────

    @staticmethod
    def _grand_piano_tone(freq, phase, t, block_s):
        tau = 2.0 * np.pi
        p = phase

        h1 = np.sin(tau * freq * t + p)
        h2_amp = max(0.04, 0.20 - (freq / 2500.0))
        h2 = h2_amp * np.sin(tau * (freq * 2.0005) * t + p)

        wave = (h1 + h2) * 0.55
        new_phase = (p + tau * freq * block_s) % tau
        return wave, new_phase

    # ── Public API ────────────────────────────────────────────────────

    def play_chord(self, midi_notes, velocity=None):
        if not midi_notes:
            return

        self.holding_gesture = True
        midi_notes = [n + self.transpose_semitones for n in midi_notes]

        if self.arp_pattern == "Off":
            if self.arp_timer.isActive():
                self.arp_timer.stop()
                self.arp_sequence.clear()
                with self._lock:
                    for d in self._arp_voices.values():
                        d["releasing"] = True

            new_set = set(midi_notes)
            with self._lock:
                cur_set = set(self._voices.keys())
                for n in new_set:
                    if n not in self._voices or self._voices[n].get("releasing", False):
                        self._voices[n] = self._make_voice(n)
                    else:
                        self._voices[n]["env"] = 1.0
                        self._voices[n]["releasing"] = False
                        self._voices[n]["attacking"] = True

                for n in (cur_set - new_set):
                    if n in self._voices:
                        self._voices[n]["releasing"] = True
        else:
            with self._lock:
                for d in self._voices.values():
                    d["releasing"] = True

            if len(midi_notes) >= 3:
                base = sorted(midi_notes)
                below = [n - 12 for n in base if n - 12 >= 21]
                above = [n + 12 for n in base if n + 12 <= 108]
                full = below + base + above

                if self.arp_pattern == "Up":
                    self.arp_sequence = full
                elif self.arp_pattern == "Down":
                    self.arp_sequence = list(reversed(full))
                elif self.arp_pattern == "Up/Down":
                    self.arp_sequence = full + list(reversed(full[1:-1]))
                elif self.arp_pattern == "Random":
                    self.arp_sequence = list(full)
                    np.random.shuffle(self.arp_sequence)
                elif self.arp_pattern == "Broken":
                    self.arp_sequence = (
                        [full[i] for i in range(0, len(full), 2)]
                        + [full[i] for i in range(1, len(full), 2)]
                    )
                else:
                    self.arp_sequence = full

                # Instant arpeggio trigger (0ms delay)
                self.arp_index = 0
                if self.arp_timer.isActive():
                    self.arp_timer.stop()
                if self.arp_sequence:
                    self.arp_timer.start(self.arp_interval)
                    self._arp_tick()

    def _arp_tick(self):
        if not self.arp_sequence:
            return

        if not self.holding_gesture:
            if self.arp_index >= len(self.arp_sequence):
                self.arp_timer.stop()
                self.arp_sequence.clear()
                with self._lock:
                    for d in self._arp_voices.values():
                        d["releasing"] = True
                return

        if self.arp_pattern == "Random":
            note = int(np.random.choice(self.arp_sequence))
        else:
            note = self.arp_sequence[self.arp_index % len(self.arp_sequence)]
            self.arp_index += 1

        self._arp_uid += 1
        uid = self._arp_uid
        with self._lock:
            self._arp_voices[uid] = {
                "freq": self._midi_to_freq(note),
                "phase": 0.0,
                "env": 0.0,
                "attacking": True,
                "pan": 0.35 if uid % 2 == 0 else 0.65,
                "releasing": False,
            }

    def set_arp_pattern(self, pattern):
        self.arp_pattern = pattern
        if pattern == "Off":
            self.arp_timer.stop()
            self.arp_sequence.clear()
            with self._lock:
                for d in self._arp_voices.values():
                    d["releasing"] = True

    def stop_chord(self):
        self.holding_gesture = False
        with self._lock:
            for d in self._voices.values():
                d["releasing"] = True

        if self.arp_pattern == "Off":
            self.arp_timer.stop()
            self.arp_sequence.clear()
            with self._lock:
                for d in self._arp_voices.values():
                    d["releasing"] = True

    def set_bpm(self, bpm):
        """Dynamically update arpeggiator speed / tempo in BPM."""
        bpm = max(40, min(240, int(bpm)))
        self.bpm = bpm
        subdiv = getattr(config, "ARPEGGIO_SUBDIVISION", 8)
        ms_per_beat = 60_000 / bpm
        self.arp_interval = int(ms_per_beat / (subdiv / 4))
        if self.arp_timer.isActive():
            self.arp_timer.setInterval(self.arp_interval)

    def set_volume(self, vol):
        self.volume = max(0.0, min(1.0, vol / 127.0))

    def set_sustain(self, enabled: bool):
        """Dynamic Sustain ON/OFF pedal toggle."""
        self.sustain_enabled = enabled

    def set_instrument(self, mode):
        pass

    def set_transpose(self, semitones):
        self.transpose_semitones = semitones

    def panic(self):
        self.holding_gesture = False
        self.arp_timer.stop()
        self.arp_sequence.clear()
        with self._lock:
            self._voices.clear()
            self._arp_voices.clear()

    def close(self):
        self.panic()
        if hasattr(self, "stream") and self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
