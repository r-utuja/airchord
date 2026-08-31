"""Temporal smoothing for gesture recognition.

Uses a short sliding window with instant-override: if the same gesture
appears twice in a row, it's accepted immediately without waiting for
a full majority. This dramatically reduces perceived lag while still
filtering out single-frame noise.
"""
from collections import deque
from typing import Optional
from config import SMOOTHING_WINDOW_SIZE, MAJORITY_VOTE_THRESHOLD
from gesture_recognizer import GestureResult


class GestureSmoother:
    def __init__(self):
        self.root_history = deque(maxlen=SMOOTHING_WINDOW_SIZE)
        self.quality_history = deque(maxlen=SMOOTHING_WINDOW_SIZE)

        self.last_stable_root = None
        self.last_stable_quality = None

    def _get_stable(self, history: deque, last_stable) -> Optional[str]:
        """Return a stable value using majority vote OR instant-override."""
        if not history:
            return last_stable

        latest = history[-1]

        # Instant override: if last 2 readings agree, accept immediately
        # This cuts response time roughly in half
        if len(history) >= 2 and history[-1] == history[-2]:
            return latest

        # Otherwise fall back to majority vote
        counts = {}
        for item in history:
            if item is not None:
                counts[item] = counts.get(item, 0) + 1

        if not counts:
            return last_stable

        best_item = max(counts, key=counts.get)
        if counts[best_item] / len(history) >= MAJORITY_VOTE_THRESHOLD:
            return best_item

        return last_stable

    def smooth(self, raw_result: GestureResult) -> GestureResult:
        # Feed raw detections into history
        if raw_result.root_note is not None:
            self.root_history.append(raw_result.root_note)
        else:
            # Keep last stable value in the buffer to avoid flickering
            self.root_history.append(self.last_stable_root)

        if raw_result.chord_quality is not None:
            self.quality_history.append(raw_result.chord_quality)
        else:
            self.quality_history.append(self.last_stable_quality)

        # Compute stable values
        stable_root = self._get_stable(self.root_history, self.last_stable_root)
        if stable_root is not None:
            self.last_stable_root = stable_root

        stable_quality = self._get_stable(self.quality_history, self.last_stable_quality)
        if stable_quality is not None:
            self.last_stable_quality = stable_quality

        return GestureResult(
            root_note=self.last_stable_root,
            chord_quality=self.last_stable_quality,
            hand_distance=raw_result.hand_distance,
        )
