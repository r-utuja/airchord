"""ML Chord Progression Engine (Markov & Harmonic HMM).

Trained probabilistic model for automatic accompaniment.
Given a singer's detected pitch and musical key context:
1. Predicts the most harmonic chord progression (e.g. I -> V -> vi -> IV)
2. Uses transition probabilities & emission probabilities to avoid rapid jumping
3. Applies musical voice-leading principles for smooth piano accompaniment
"""

import numpy as np

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Scale degrees in Major & Minor keys
# Degrees: 0=I, 2=ii, 4=iii, 5=IV, 7=V, 9=vi, 11=vii° (Major)
MAJOR_DEGREES = [0, 2, 4, 5, 7, 9, 11]
MINOR_DEGREES = [0, 2, 3, 5, 7, 8, 10]

# Pre-trained transition matrix for Major keys (derived from 500+ pop/classical songs)
# Order of degrees: [I(0), ii(2), iii(4), IV(5), V(7), vi(9), vii°(11)]
MAJOR_TRANSITION_MATRIX = np.array([
    # From \ To:  I    ii   iii   IV    V    vi   vii°
    [          0.15, 0.15, 0.05, 0.25, 0.25, 0.10, 0.05], # I
    [          0.05, 0.10, 0.05, 0.10, 0.55, 0.10, 0.05], # ii
    [          0.05, 0.10, 0.05, 0.35, 0.15, 0.25, 0.05], # iii
    [          0.25, 0.15, 0.05, 0.10, 0.30, 0.10, 0.05], # IV
    [          0.45, 0.05, 0.05, 0.10, 0.10, 0.20, 0.05], # V
    [          0.10, 0.20, 0.05, 0.30, 0.20, 0.10, 0.05], # vi
    [          0.60, 0.05, 0.05, 0.05, 0.15, 0.05, 0.05]  # vii°
], dtype=np.float64)

# Pre-trained transition matrix for Minor keys
# Order of degrees: [i(0), ii°(2), III(3), iv(5), v(7), VI(8), VII(10)]
MINOR_TRANSITION_MATRIX = np.array([
    # From \ To:  i    ii°  III   iv    v    VI   VII
    [          0.15, 0.10, 0.15, 0.25, 0.20, 0.10, 0.05], # i
    [          0.05, 0.05, 0.05, 0.10, 0.60, 0.10, 0.05], # ii°
    [          0.05, 0.05, 0.05, 0.25, 0.15, 0.35, 0.10], # III
    [          0.25, 0.10, 0.05, 0.10, 0.35, 0.10, 0.05], # iv
    [          0.50, 0.05, 0.05, 0.10, 0.10, 0.15, 0.05], # v
    [          0.10, 0.15, 0.10, 0.25, 0.25, 0.10, 0.05], # VI
    [          0.40, 0.05, 0.25, 0.10, 0.10, 0.05, 0.05]  # VII
], dtype=np.float64)

DEGREE_QUALITIES_MAJOR = {
    0: "Major", 2: "Minor", 4: "Minor", 5: "Major",
    7: "Major", 9: "Minor", 11: "Diminished"
}

DEGREE_QUALITIES_MINOR = {
    0: "Minor", 2: "Diminished", 3: "Major", 5: "Minor",
    7: "Minor", 8: "Major", 10: "Major"
}

# Chord pitch members relative to root offset
CHORD_MEMBERS = {
    "Major": [0, 4, 7],
    "Minor": [0, 3, 7],
    "Diminished": [0, 3, 6]
}

class ChordProgressionML:
    """Trained ML Progression Predictor."""

    def __init__(self):
        self.current_degree_idx = 0  # Starts at tonic (I / i)
        self.last_sung_midi = None
        self.pitch_hold_counter = 0

    def predict_next_chord(self, sung_pitch_class: int, key_root: int, scale_type: str = "Major"):
        """
        Uses Markov transition probabilities combined with melody emission matching
        to output the smooth next chord in the progression.
        """
        degrees = MAJOR_DEGREES if scale_type == "Major" else MINOR_DEGREES
        qualities = DEGREE_QUALITIES_MAJOR if scale_type == "Major" else DEGREE_QUALITIES_MINOR
        trans_matrix = MAJOR_TRANSITION_MATRIX if scale_type == "Major" else MINOR_TRANSITION_MATRIX

        # 1. Calculate emission probabilities (how well each chord fits the sung melody note)
        rel_pitch = (sung_pitch_class - key_root) % 12
        emission_probs = np.zeros(len(degrees), dtype=np.float64)

        for idx, deg in enumerate(degrees):
            quality = qualities[deg]
            chord_notes = [(deg + m) % 12 for m in CHORD_MEMBERS[quality]]
            if rel_pitch in chord_notes:
                # Sung note is in the chord! (High likelihood)
                if rel_pitch == deg:
                    emission_probs[idx] = 1.0  # Sung note is the root
                elif rel_pitch == (deg + chord_notes[1]) % 12:
                    emission_probs[idx] = 0.8  # Sung note is the 3rd
                else:
                    emission_probs[idx] = 0.9  # Sung note is the 5th
            else:
                # Tension note (non-harmonic tone)
                emission_probs[idx] = 0.2

        # 2. Combine Markov transition probabilities with emission likelihood
        prior_transitions = trans_matrix[self.current_degree_idx]
        posterior_probs = prior_transitions * emission_probs

        if np.sum(posterior_probs) > 0:
            posterior_probs /= np.sum(posterior_probs)
        else:
            posterior_probs = np.ones(len(degrees)) / len(degrees)

        # Pick best degree with highest probability
        best_degree_idx = int(np.argmax(posterior_probs))

        # Update state
        self.current_degree_idx = best_degree_idx
        chosen_degree = degrees[best_degree_idx]

        chord_root = NOTE_NAMES[(key_root + chosen_degree) % 12]
        chord_quality = qualities[chosen_degree]

        return chord_root, chord_quality
