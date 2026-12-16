# AirChord

**Play piano chords with your hands in the air, or just sing and let AirChord accompany you.**

AirChord is a desktop instrument that uses a webcam and a microphone. One hand picks the root note, the other hand picks the chord type, and a built-in piano synthesizer plays it. In Auto Chord mode it listens to your voice, works out the key, and chooses chords that fit what you're singing.

<!-- DEMO: replace with a 10–15 second GIF of gesture mode, then auto-chord mode -->
<p align="center"><i>Demo GIF coming soon</i></p>

---

## The problem

Accompanying yourself on piano takes years of practice: finger technique, chord shapes and music theory. Many singers and beginners can hear the chords they want but can't play them. AirChord removes the instrument: hand shapes become chords, and in Auto Chord mode your voice drives the harmony. All it needs is a laptop webcam and microphone.

## Features

- **Gesture mode:** finger counts and hand tilt on two hands select any of 12 root notes and 11 chord types.
- **Auto Chord mode:** real-time pitch detection, key detection and a Markov-model chord predictor follow your singing.
- **Tempo following:** the arpeggiator matches the speed of your singing, using the gaps between vocal onsets.
- **Built-in piano synth:** no samples or MIDI device needed. Chords are voiced with a bass note, the middle chord tones and an optional upper fifth.
- **Controls:** arpeggio patterns (Up, Down, Up/Down, Random, Broken), sustain, inversions, octave (low, mid, high), transpose (±12 semitones), volume and a panic button.
- **Live feedback:** a mirrored camera view with the hand skeleton drawn on it, the current chord name, note badges and an animated piano keyboard.

## Gesture map

The camera view is mirrored, so it works like a mirror. Tilting a hand more than 25° picks the second option.

| Fingers | Left hand: root (upright / tilted) | Right hand: chord (upright / tilted) |
|:-:|:-:|:-:|
| 0 (fist) | A / A# | Mute / Power chord |
| 1 | C / C# | Major / Major 7 |
| 2 | D / D# | Minor / Minor 7 |
| 3 | E / F | Dominant 7 / Half-dim 7 |
| 4 | F / F# | Sus4 / Sus2 |
| 5 | G / G# | Diminished / Augmented |

## Architecture

```mermaid
flowchart LR
    subgraph Video["Camera thread (QThread)"]
        CAM[Webcam frame<br/>OpenCV] --> HL[MediaPipe Hand Landmarker<br/>21 3D points per hand]
    end
    subgraph Gesture["Gesture pipeline"]
        HL --> GR[Gesture recognizer<br/>finger count + tilt]
        GR --> SM[Temporal smoother<br/>sliding-window vote]
    end
    subgraph Voice["Microphone callback"]
        MIC[Mic audio<br/>sounddevice] --> PD[Pitch detection<br/>FFT autocorrelation]
        PD --> KD[Key detection<br/>pitch-class histogram]
        KD --> ML[Chord predictor<br/>Markov transitions × melody fit]
    end
    SM --> MT[Music theory<br/>chord voicing]
    ML --> MT
    MT --> AE[Audio engine<br/>additive piano synth + arpeggiator]
    AE --> OUT[Speakers]
    SM --> UI[PyQt6 UI<br/>video, chord, piano]
    ML --> UI
```

Video, microphone input and audio output each run on their own thread or callback, so hand tracking never blocks sound.

## How it works

| Stage | Approach | File |
|---|---|---|
| Hand tracking | MediaPipe Tasks Hand Landmarker (`hand_landmarker.task`), up to 2 hands | `hand_detector.py`, `camera.py` |
| Finger counting | A finger counts as extended if its tip is more than 1.22× as far from the wrist as its knuckle is (3D distance, so it still works when the hand is rotated) | `gesture_recognizer.py` |
| Tilt | Angle of the wrist-to-middle-knuckle line from vertical | `gesture_recognizer.py` |
| Smoothing | 3-frame window: two matching frames in a row are accepted at once, otherwise a majority vote | `gesture_smoothing.py` |
| Pitch | Hann window, FFT autocorrelation, YIN-style first dip; 60–1200 Hz range, silence and confidence gates, median smoothing | `pitch_detector.py` |
| Key | Decaying histogram of sung pitch classes, matched against major and minor scale templates | `pitch_detector.py` |
| Chord choice | Next chord = transition probability (hand-tuned from common progressions such as I–V–vi–IV) × how well the sung note fits each chord | `chord_ml_model.py` |
| Sound | Additive synthesis (fundamental + soft 2nd harmonic), exponential decay envelope, gain staging | `audio_engine.py` |

## Tech stack

Python · OpenCV · MediaPipe · NumPy · sounddevice (PortAudio) · PyQt6

## Run it

You need Python 3.10 or newer (with a MediaPipe wheel for your version), a webcam and a microphone.

```bash
git clone https://github.com/r-utuja/airchord.git
cd airchord
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

On macOS, install PortAudio first: `brew install portaudio`. The hand-tracking model (`hand_landmarker.task`) is included in the repo.

Tuning options (camera resolution, tilt threshold, smoothing window, default octave and tempo) are in [`config.py`](config.py).

## Project structure

```
main.py                app entry point, wires the components together
ui.py                  PyQt6 main window, controls, gesture guide
piano_widget.py        animated keyboard (QPainter)
camera.py              webcam capture thread
hand_detector.py       MediaPipe wrapper and landmark drawing
gesture_recognizer.py  landmarks to root note and chord type
gesture_smoothing.py   frame-to-frame stabilisation
pitch_detector.py      mic input, pitch, key and tempo tracking
chord_ml_model.py      Markov chord-progression predictor
music_theory.py        chord formulas and voicings
audio_engine.py        piano synthesizer and arpeggiator
config.py              tunable constants
```

## Challenges

- **Latency vs. flicker:** raw per-frame gestures flicker between chords. A plain majority vote adds lag, so the smoother accepts a gesture at once when two frames in a row agree and only falls back to voting when they don't.
- **Rotation:** comparing 2D finger positions fails when the hand turns, so finger counting uses 3D distances from the wrist instead.
- **Real-time audio:** the synth runs inside the audio callback with locks around shared state, and the camera work stays off the UI thread so the audio never stutters.
- **Jumpy auto-chords:** choosing a chord from the current note alone changes chords on every note. Weighting by transition probabilities from the previous chord makes the progressions sound musical.

## Possible improvements

- Learn the transition matrix from a chord dataset instead of setting it by hand
- Use Viterbi decoding over a short window instead of a greedy choice for each note
- Add MIDI output so AirChord can drive any software instrument
- Add unit tests for the gesture mapping and chord voicing

## License

MIT. See [LICENSE](LICENSE).
