# AirChord: Empowering Musical Expression Through Spatial Gestures and Intelligent Accompaniment

AirChord is an impact-driven, real-time computer vision and digital signal processing (DSP) application that democratizes music creation. By transforming physical hand gestures and vocal pitch into rich, expressive piano accompaniment, AirChord breaks down the physical and technical barriers of traditional instrument performance, enabling singers, educators, and creators to perform and harmonize instantly.

---

## 🌟 The Problem & Impact

### The Problem
Traditional musical instruments require years of fine motor training, physical dexterity, and music theory comprehension to play expressive chord accompaniments. This steep learning curve excludes millions of passionate vocalists, hobbyists, and individuals with physical accessibility challenges from experiencing the joy of live instrumental performance.

### The Impact (AirChord's Solution)
AirChord provides a zero-hardware-cost, screen-spatial instrument that bridges the gap between intent and performance. 
- **Accessibility:** Enables individuals with physical limitations to play full polyphonic chord progressions using simple hand postures.
- **Vocal Harmony Automation:** Employs real-time machine learning (Markov Chain progression matching) and DSP-driven pitch tracking to follow a singer's voice, playing perfectly voiced, synchronized accompaniments automatically.
- **Creative Freedom:** Allows vocalists to focus entirely on their vocal performance while the system dynamically handles tempo syncing, key changes, and harmonic resolutions.

---

## 🛠️ Tech Stack & Architecture

AirChord is built entirely in Python using a highly responsive, multi-threaded architecture designed to keep audio latency sub-50ms and video processing at a stable 30 FPS.

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Core Runtime** | Python 3.10+ | Primary language powering concurrent processing, computer vision, and DSP pipelines. |
| **Computer Vision** | Google MediaPipe | Runs a lightweight 3D Hand Landmarker TFLite model on the CPU to detect 21 spatial coordinates per hand. |
| **Signal Processing** | NumPy | Powering real-time additive synthesizer wave generation, Fast Fourier Transforms (FFT), and DSP windowing functions. |
| **Audio I/O** | PortAudio / `sounddevice` | Low-latency audio rendering callback thread running at 44.1 kHz, and microphone capture stream. |
| **Machine Learning** | Custom Markov HMM | Probabilistic chord progression generator that combines melody emission matching with pop/classical transition probability matrices. |
| **Desktop UI** | PyQt6 | Frosted glassmorphism interface utilizing custom `QPainter` rendering for the animated virtual piano keys. |

---

## 🚀 Local Installation

Get AirChord running on your local machine with these setup instructions.

### Prerequisites
- **Python:** Python 3.10 or 3.11 is recommended.
- **Peripherals:** A functioning webcam and microphone.
- **Supported OS:** Windows, macOS, or Linux.

### Setup Instructions

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/your-username/airchord.git
   cd airchord
   ```

2. **Configure Virtual Environment (Recommended):**
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies:**
   Install both standard and system-level audio dependencies.
   ```bash
   pip install -r requirements.txt
   pip install sounddevice
   ```
   *(Note: Ensure you have system-level PortAudio installed. On macOS: `brew install portaudio`)*

4. **Verify Model Assets:**
   Ensure `hand_landmarker.task` is located in the root directory. If it is missing, download the Hand Landmarker task file from Google MediaPipe and place it in the project root.

5. **Run the Application:**
   ```bash
   python main.py
   ```

---

## 🎮 Usage Rules & Interface Control

AirChord supports two distinct, highly responsive modes of operation.

### 1. Gesture Performance Mode (Manual)
Hold up your hands in front of the camera (default mode). The camera stream is mirrored to act as a natural reflection.
- **Left Hand (Root Note):** Controls the root pitch of the chord.
  - ✊ **0 Fingers (Fist):** A note (tilt hand >25° for A#)
  - ☝️ **1 Finger:** C note (tilt hand >25° for C#)
  - ✌️ **2 Fingers:** D note (tilt hand >25° for D#)
  - 🤟 **3 Fingers:** E note (tilt hand >25° for F)
  - ✋ **4 Fingers:** F note (tilt hand >25° for F#)
  - 🖐️ **5 Fingers:** G note (tilt hand >25° for G#)
- **Right Hand (Chord Quality):** Controls the harmonic flavor/type.
  - ✊ **0 Fingers (Fist):** Stop/Mute Chord
  - ☝️ **1 Finger:** Major chord
  - ✌️ **2 Fingers:** Minor chord
  - 🤟 **3 Fingers:** Dominant 7th chord
  - ✋ **4 Fingers:** Sus4 chord
  - 🖐️ **5 Fingers:** Diminished chord

### 2. Auto-Chord Mode (Autonomous)
Toggle **AUTO CHORD: ON** in the header.
- **Singing Pitch Tracking:** Sing a monophonic pitch. AirChord will track your pitch class (C, D, E...) using real-time autocorrelation.
- **Intelligent Accompaniment:** The custom Markov HMM model matches your sung notes to a detected key scale and plays harmonically resolved chords automatically.
- **Rhythmic Syncing:** The vocal onset tracker calculates your singing tempo and automatically aligns the arpeggiator speed (BPM) to match.

### ⚙️ Performance Adjustments
- **Sustain:** Toggle **SUSTAIN** ON/OFF to control whether notes ring out smoothly or end in a staccato decay.
- **Octave Register:** Instantly switch between **LOW** (Octave 2), **MID** (Octave 3), and **HIGH** (Octave 4) registers.
- **Transpose:** Transpose key centers on the fly by semitones (`-12` to `+12`) using the semitone controls.

---

## ⚙️ Configuration Guidelines

All default threshold behaviors can be adjusted in the [`config.py`](file:///C:/Users/Admin/Documents/antigravity/silly-galileo/config.py) file:

- **Camera Calibration:** Modify `CAMERA_WIDTH`, `CAMERA_HEIGHT`, and `CAMERA_FPS` to match your webcam's capabilities.
- **Hand Sensitivity:**
  - Adjust `TILT_THRESHOLD_DEGREES` (default: `25.0`) to increase or decrease the tilt threshold required to toggle sharp/flat notes.
  - Modify `SMOOTHING_WINDOW_SIZE` (default: `3`) to balance gesture responsiveness against camera noise. A smaller window size is more reactive but can be twitchy under poor lighting.
- **Default Accompaniment:**
  - `DEFAULT_OCTAVE` (default: `3`) configures the base voicing range.
  - `ARPEGGIO_BPM` (default: `110`) sets the default arpeggiation speed when vocal sync is disabled.
