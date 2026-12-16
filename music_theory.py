"""Music theory logic for chords, scale voicings, and pitch maps.

Builds warm, balanced chord voicings optimized for vocal accompaniment:
  • Bass / Root note in a lower register for a solid foundation
  • Full chord tones (triads/7ths) in the middle register
  • Controlled higher extensions only where appropriate
"""

# 12 chromatic pitches
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

CHORD_FORMULAS = {
    "Major":        (0, 4, 7),
    "Minor":        (0, 3, 7),
    "Dominant 7":   (0, 4, 7, 10),
    "Major 7":      (0, 4, 7, 11),
    "Minor 7":      (0, 3, 7, 10),
    "Diminished":   (0, 3, 6),
    "Diminished 7": (0, 3, 6, 9),
    "Half-Dim 7":   (0, 3, 6, 10),
    "Augmented":    (0, 4, 8),
    "Sus2":         (0, 2, 7),
    "Sus4":         (0, 5, 7),
    "Power":        (0, 7),
}


def get_note_index(note_name: str) -> int:
    try:
        return NOTE_NAMES.index(note_name)
    except ValueError:
        return 0


def get_midi_note(note_name: str, octave: int) -> int:
    """Return MIDI note number for target register (e.g. C3 = 48, C4 = 60)."""
    return (octave + 1) * 12 + get_note_index(note_name)


def build_chord(root_name: str, quality: str, octave: int, inversion: int = 0) -> list[int]:
    """Build a warm, balanced accompaniment chord voicing.
    
    Structure:
      1. Bass/Root Note: 1 octave below the middle register for depth and warmth.
      2. Middle Register: Full chord voicing (triad/7th with inversions).
      3. Controlled Upper Extension: High note doubling only when musically appropriate.
    """
    if quality not in CHORD_FORMULAS or not root_name:
        return []

    # Center root MIDI note for the target octave register
    root_midi = get_midi_note(root_name, octave)
    intervals = CHORD_FORMULAS[quality]

    # 1. Lower Register Bass Note (Root note an octave below for warmth)
    bass_note = root_midi - 12
    if bass_note < 21:  # Piano minimum (A0 = 21)
        bass_note += 12

    # 2. Middle Register Chord Tones
    middle_notes = [root_midi + interval for interval in intervals]

    # Apply inversion to middle register tones
    num_middle = len(middle_notes)
    if num_middle > 0 and inversion > 0:
        for i in range(inversion % num_middle):
            middle_notes[i] += 12
    middle_notes.sort()

    # Combine bass + middle notes
    voiced_notes = [bass_note] + middle_notes

    # 3. Controlled Upper Extension (only double the 5th an octave up for 3-note triads if appropriate)
    if len(intervals) == 3 and (root_midi + 19) < 96:
        upper_fifth = root_midi + 7 + 12
        if upper_fifth not in voiced_notes:
            voiced_notes.append(upper_fifth)

    # Sort and remove any duplicates
    return sorted(list(dict.fromkeys(voiced_notes)))


def get_chord_display_name(root: str, quality: str) -> str:
    if not root or not quality:
        return ""
    if quality == "Major":
        return root
    if quality == "Power":
        return f"{root}5"
    q_map = {
        "Minor":        "m",
        "Dominant 7":   "7",
        "Major 7":      "maj7",
        "Minor 7":      "m7",
        "Diminished":   "dim",
        "Diminished 7": "dim7",
        "Half-Dim 7":   "m7b5",
        "Augmented":    "aug",
        "Sus2":         "sus2",
        "Sus4":         "sus4",
    }
    return f"{root}{q_map.get(quality, quality)}"


def get_note_names(midi_notes: list[int]) -> list[str]:
    """Return unique note names in the chord for badge display."""
    seen = []
    for note in midi_notes:
        name = NOTE_NAMES[note % 12]
        if name not in seen:
            seen.append(name)
    return seen


def get_tanpura_notes(root_name: str, octave: int) -> list[int]:
    """Tanpura drone notes (kept for API compatibility)."""
    if not root_name:
        return []
    root_midi = get_midi_note(root_name, octave)
    return [root_midi + 7, root_midi + 12, root_midi + 12, root_midi]
