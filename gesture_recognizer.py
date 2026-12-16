"""Rotation-invariant 3D gesture recognition mapping landmarks to notes and chords."""
import math
from dataclasses import dataclass
from typing import Optional
from config import TILT_THRESHOLD_DEGREES


@dataclass
class GestureResult:
    root_note: Optional[str] = None
    chord_quality: Optional[str] = None
    hand_distance: float = 0.5


def dist_3d(p1, p2) -> float:
    """Calculate 3D Euclidean distance between two landmarks."""
    return math.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2 + (p1.z - p2.z)**2)


def get_tilt_angle(landmarks) -> float:
    """Calculate hand tilt angle from vertical based on wrist to middle finger MCP."""
    wrist = landmarks[0]
    middle_mcp = landmarks[9]
    dx = middle_mcp.x - wrist.x
    dy = middle_mcp.y - wrist.y
    angle_rad = math.atan2(dx, -dy)
    return abs(math.degrees(angle_rad))


def is_finger_extended(landmarks, tip_idx, mcp_idx) -> bool:
    """Check if a finger is extended using 3D distance from wrist.
    
    Rotation-invariant: an extended finger tip is always significantly 
    further from the wrist (landmark 0) than its base MCP joint.
    """
    wrist = landmarks[0]
    tip_dist = dist_3d(wrist, landmarks[tip_idx])
    mcp_dist = dist_3d(wrist, landmarks[mcp_idx])
    return tip_dist > (mcp_dist * 1.22)


def is_thumb_extended(landmarks, handedness) -> bool:
    """Check if thumb is extended using 3D distance relative to index MCP."""
    wrist = landmarks[0]
    thumb_tip = landmarks[4]
    thumb_mcp = landmarks[2]
    return dist_3d(wrist, thumb_tip) > dist_3d(wrist, thumb_mcp) * 1.25


def count_fingers(landmarks, handedness) -> int:
    """Count number of extended fingers (0-5) accurately."""
    count = 0

    # 4 fingers: Index(8/5), Middle(12/9), Ring(16/13), Pinky(20/17)
    finger_tips = [8, 12, 16, 20]
    finger_mcps = [5, 9, 13, 17]

    for tip, mcp in zip(finger_tips, finger_mcps):
        if is_finger_extended(landmarks, tip, mcp):
            count += 1

    # Thumb
    if is_thumb_extended(landmarks, handedness):
        count += 1

    return count


# ── Root note mapping (Left Hand) ──────────────────────────────────

ROOT_MAP = {
    0: ("A",  "A#"),
    1: ("C",  "C#"),
    2: ("D",  "D#"),
    3: ("E",  "F"),
    4: ("F",  "F#"),
    5: ("G",  "G#"),
}


def recognize_left_hand(fingers: int, tilt: float) -> str:
    """Map left hand gesture to root note."""
    is_tilted = tilt > TILT_THRESHOLD_DEGREES
    notes = ROOT_MAP.get(fingers, ("C", "C"))
    return notes[1] if is_tilted else notes[0]


# ── Chord quality mapping (Right Hand) ────────────────────────────

QUALITY_MAP = {
    1: ("Major",      "Major 7"),
    2: ("Minor",      "Minor 7"),
    3: ("Dominant 7", "Half-Dim 7"),
    4: ("Sus4",       "Sus2"),
    5: ("Diminished", "Augmented"),
}


def recognize_right_hand(fingers: int, tilt: float) -> Optional[str]:
    """Map right hand gesture to chord quality. Fist = Mute."""
    is_tilted = tilt > TILT_THRESHOLD_DEGREES

    if fingers == 0:
        return "Power" if is_tilted else "Mute"

    qualities = QUALITY_MAP.get(fingers, ("Major", "Major"))
    return qualities[1] if is_tilted else qualities[0]


def recognize(hands_data) -> GestureResult:
    """Process all detected hands and return a combined gesture result."""
    result = GestureResult()

    for hand in hands_data:
        landmarks = hand["landmarks"]
        handedness = hand["handedness"]

        fingers = count_fingers(landmarks, handedness)
        tilt = get_tilt_angle(landmarks)

        if handedness == "Right":
            result.root_note = recognize_left_hand(fingers, tilt)
        else:
            result.chord_quality = recognize_right_hand(fingers, tilt)

    return result
