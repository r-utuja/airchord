"""AirChord — Main Window & UI.

Features:
  1. Hand Gesture Guide ("?" / Know More dialog)
  2. 3-Range Octave System (LOW = Oct 2, MIDDLE = Oct 3, HIGH = Oct 4)
  3. Independent Semitone Transpose (-12 to +12) and Octave controls
  4. Sustain Pedal Toggle (ON / OFF)
  5. Independent Auto-Chord Toggle (ON / OFF)
  6. Independent Gesture Mode Toggle (ON / OFF)
  7. Arpeggio Speed & Master Volume Sliders
  8. Clean Glassmorphism Theme (No sidebar stars)
"""

import sys
import numpy as np
import cv2

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QGraphicsDropShadowEffect, QSizePolicy,
    QComboBox, QSlider, QSpacerItem, QDialog, QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSlot, QTimer
from PyQt6.QtGui import QImage, QPixmap, QFont, QColor

from piano_widget import PianoWidget
import config

# ── Palette ────────────────────────────────────────────────────────────
BG_DARK      = "#050711"
BG_CARD      = "rgba(14, 18, 32, 0.88)"
BORDER_GLOW  = "rgba(0, 243, 255, 0.20)"
ACCENT_CYAN  = "#00F3FF"
ACCENT_MINT  = "#00FF88"
ACCENT_GOLD  = "#FFD700"
TEXT_LIGHT   = "#F5F8FF"
TEXT_DIM     = "#6E7A96"
DANGER_RED   = "#FF2A5F"

NOTE_COLOURS = [
    "#FF3B5C", "#FF9F2A", "#FFD700", "#A8FF3B",
    "#00FF88", "#00F3FF", "#3B8BFF", "#8A3BFF",
    "#D93BFF", "#FF3BBD", "#FF3B82", "#FF6B3B",
]

_BTN = f"""
QPushButton {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(0, 243, 255, 0.08), stop:1 rgba(0, 255, 136, 0.05));
    color: {TEXT_LIGHT};
    border: 1px solid {BORDER_GLOW};
    border-radius: 8px;
    padding: 7px 12px;
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.5px;
}}
QPushButton:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {ACCENT_CYAN}, stop:1 {ACCENT_MINT});
    color: #050711;
    border-color: {ACCENT_CYAN};
}}
QPushButton:pressed {{
    background: {ACCENT_GOLD};
    color: #050711;
}}
"""

_BTN_ACTIVE = _BTN.replace("rgba(0, 243, 255, 0.08)", ACCENT_CYAN).replace(
    "rgba(0, 255, 136, 0.05)", ACCENT_MINT
).replace(f"color: {TEXT_LIGHT}", "color: #050711")

_BTN_STOP = f"""
QPushButton {{
    background: rgba(255, 255, 255, 0.04);
    color: {TEXT_LIGHT};
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 8px;
    padding: 7px 14px;
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
}}
QPushButton:hover {{
    background: rgba(255, 255, 255, 0.15);
    color: #FFFFFF;
    border-color: rgba(255, 255, 255, 0.35);
}}
"""

_COMBO = f"""
QComboBox {{
    background: rgba(0, 243, 255, 0.05);
    color: {TEXT_LIGHT};
    border: 1px solid {BORDER_GLOW};
    border-radius: 8px;
    padding: 5px 10px;
    font-family: 'Inter', 'Segoe UI', sans-serif;
    font-size: 11px;
    font-weight: 700;
    min-width: 100px;
}}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox::down-arrow {{ image: none; border: none; }}
QComboBox QAbstractItemView {{
    background: #0C101E;
    color: {TEXT_LIGHT};
    selection-background-color: {ACCENT_CYAN};
    selection-color: #050711;
    border: 1px solid {BORDER_GLOW};
    border-radius: 6px;
    padding: 4px;
}}
"""

_SLIDER = f"""
QSlider::groove:horizontal {{
    height: 6px;
    background: rgba(255, 255, 255, 0.08);
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT_CYAN}, stop:1 {ACCENT_MINT});
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: #FFFFFF;
    border: 2px solid {ACCENT_CYAN};
    width: 14px;
    margin-top: -4px;
    margin-bottom: -4px;
    border-radius: 7px;
}}
QSlider::handle:horizontal:hover {{
    background: {ACCENT_GOLD};
    border-color: {ACCENT_GOLD};
}}
"""


class GlassCard(QFrame):
    """Clean glassmorphism card without random decorative stars."""

    def __init__(self, parent=None, glow_color=ACCENT_CYAN):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_CARD};
                border: 1px solid {BORDER_GLOW};
                border-radius: 18px;
            }}
        """)
        s = QGraphicsDropShadowEffect()
        s.setBlurRadius(24)
        s.setColor(QColor(glow_color))
        s.setOffset(0, 0)
        self.setGraphicsEffect(s)


class GestureGuideDialog(QDialog):
    """Clean guide showing all supported hand gestures and app controls."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AirChord — Hand Gesture & Control Guide")
        self.setFixedSize(580, 520)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: #0A0E1A;
                border: 1px solid {BORDER_GLOW};
                border-radius: 14px;
            }}
            QLabel {{
                color: {TEXT_LIGHT};
                font-family: 'Inter', 'Segoe UI', sans-serif;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        title = QLabel("HAND GESTURE & PERFORMANCE GUIDE")
        title.setFont(QFont("Inter", 14, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {ACCENT_CYAN}; letter-spacing: 2px;")
        layout.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setSpacing(12)

        def add_section(header_text, body_text):
            sec_title = QLabel(header_text)
            sec_title.setFont(QFont("Inter", 11, QFont.Weight.Bold))
            sec_title.setStyleSheet(f"color: {ACCENT_MINT}; margin-top: 6px;")
            cl.addWidget(sec_title)

            sec_body = QLabel(body_text)
            sec_body.setFont(QFont("Inter", 10))
            sec_body.setStyleSheet(f"color: {TEXT_LIGHT}; line-height: 140%;")
            sec_body.setWordWrap(True)
            cl.addWidget(sec_body)

        add_section(
            "LEFT HAND — ROOT NOTE SELECTION",
            "Hold up your Left Hand to set the root note:\n"
            "  • 0 Fingers (Fist): A  (Tilted: A#)\n"
            "  • 1 Finger: C  (Tilted: C#)\n"
            "  • 2 Fingers: D  (Tilted: D#)\n"
            "  • 3 Fingers: E  (Tilted: F)\n"
            "  • 4 Fingers: F  (Tilted: F#)\n"
            "  • 5 Fingers: G  (Tilted: G#)\n"
            "  * Tilt your hand >25 degrees to select the sharp (#) variant!"
        )

        add_section(
            "RIGHT HAND — CHORD QUALITY SELECTION",
            "Hold up your Right Hand to choose the chord type:\n"
            "  • 0 Fingers (Fist): Mute / Stop  (Tilted: Power Chord)\n"
            "  • 1 Finger: Major  (Tilted: Major 7)\n"
            "  • 2 Fingers: Minor  (Tilted: Minor 7)\n"
            "  • 3 Fingers: Dominant 7  (Tilted: Half-Dim 7)\n"
            "  • 4 Fingers: Sus4  (Tilted: Sus2)\n"
            "  • 5 Fingers: Diminished  (Tilted: Augmented)"
        )

        add_section(
            "INDEPENDENT MODES & CONTROLS",
            "• GESTURE MODE (ON/OFF): Enables or disables camera gesture tracking.\n"
            "• AUTO CHORD (ON/OFF): Uses microphone to detect singing pitch & ML progressions.\n"
            "• OCTAVE (LOW / MIDDLE / HIGH): Sets chord register (Low=Oct 2, Mid=Oct 3, High=Oct 4).\n"
            "• TRANSPOSE (-SEMI / +SEMI): Transposes key by semitones (-12 to +12).\n"
            "• SUSTAIN (ON/OFF): Toggles smooth sustained hold vs staccato release."
        )

        scroll.setWidget(content)
        layout.addWidget(scroll, 1)

        close_btn = QPushButton("CLOSE GUIDE")
        close_btn.setStyleSheet(_BTN)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)


class MainWindow(QMainWindow):
    def __init__(self, audio_engine, camera_thread, hand_detector,
                 gesture_recognizer, gesture_smoother, music_theory,
                 pitch_detector=None):
        super().__init__()
        self.audio     = audio_engine
        self.camera    = camera_thread
        self.detector  = hand_detector
        self.recognizer = gesture_recognizer
        self.smoother  = gesture_smoother
        self.theory    = music_theory
        self.pitch_det = pitch_detector

        # State Variables
        self.current_octave    = getattr(config, "DEFAULT_OCTAVE", 3)  # Middle = 3
        self.current_inversion = 0
        self.transpose         = 0
        self.volume_level      = 100
        self.bpm_val           = getattr(config, "ARPEGGIO_BPM", 110)
        self.last_chord_name   = ""
        self._last_result      = None

        # Independent Toggles
        self.gesture_enabled   = True
        self.auto_chord_enabled = False
        self.sustain_enabled   = True

        self.audio.set_instrument("Piano")
        self.audio.set_volume(self.volume_level)
        self.audio.set_bpm(self.bpm_val)
        self.audio.set_sustain(self.sustain_enabled)

        self._build_ui()

        self.camera.frame_processed.connect(self.on_frame_processed)
        self.camera.start()

        # Auto-chord polling timer
        self._auto_timer = QTimer()
        self._auto_timer.timeout.connect(self._poll_pitch)

    # ════════════════════════════════════════════════════════════════════
    #  Build UI
    # ════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        self.setWindowTitle("AIRCHORD — Harmonic Performance Engine")
        self.resize(1320, 860)
        self.setMinimumSize(960, 640)
        self.setStyleSheet(f"""
            QMainWindow {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {BG_DARK}, stop:0.5 #0A0D1A, stop:1 #060814);
            }}
            QLabel {{
                color: {TEXT_LIGHT};
                font-family: 'Inter', 'Segoe UI', sans-serif;
                background: transparent;
                border: none;
            }}
        """)

        root = QWidget()
        self.setCentralWidget(root)
        root_lay = QVBoxLayout(root)
        root_lay.setContentsMargins(20, 14, 20, 14)
        root_lay.setSpacing(14)

        # ── Header ─────────────────────────────────────────────────────
        hdr = QHBoxLayout()
        brand = QLabel("AIRCHORD")
        brand.setFont(QFont("Inter", 22, QFont.Weight.ExtraBold))
        brand.setStyleSheet(f"color: {ACCENT_CYAN}; letter-spacing: 4px;")
        hdr.addWidget(brand)
        hdr.addStretch()

        # Independent Feature Toggles in Header
        self.gesture_btn = QPushButton("GESTURE: ON")
        self.gesture_btn.setStyleSheet(_BTN_ACTIVE)
        self.gesture_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.gesture_btn.clicked.connect(self._toggle_gesture_mode)
        hdr.addWidget(self.gesture_btn)

        self.auto_btn = QPushButton("AUTO CHORD: OFF")
        self.auto_btn.setStyleSheet(_BTN)
        self.auto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.auto_btn.clicked.connect(self._toggle_auto_chord)
        hdr.addWidget(self.auto_btn)

        # "?" Know More Guide Button
        guide_btn = QPushButton("?")
        guide_btn.setFixedSize(34, 34)
        guide_btn.setStyleSheet(_BTN)
        guide_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        guide_btn.setToolTip("Hand Gesture & Control Guide")
        guide_btn.clicked.connect(self._open_gesture_guide)
        hdr.addWidget(guide_btn)

        self.transpose_lbl = QLabel("TRANSPOSE: 0")
        self.transpose_lbl.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        self.transpose_lbl.setStyleSheet(f"color:{ACCENT_MINT}; letter-spacing: 1px;")
        hdr.addWidget(self.transpose_lbl)
        root_lay.addLayout(hdr)

        # ── Body ───────────────────────────────────────────────────────
        body = QHBoxLayout()
        body.setSpacing(16)
        root_lay.addLayout(body, 1)

        # Video Viewport in Clean Glass Card
        vc = GlassCard(glow_color="rgba(0, 243, 255, 0.12)")
        vl = QVBoxLayout(vc)
        vl.setContentsMargins(10, 10, 10, 10)
        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setSizePolicy(QSizePolicy.Policy.Expanding,
                                       QSizePolicy.Policy.Expanding)
        self.video_label.setMinimumSize(560, 420)
        vl.addWidget(self.video_label)
        body.addWidget(vc, 60)

        # ── Control & Performance Panel in Clean Glass Card ────────────
        sc = GlassCard(glow_color="rgba(0, 255, 136, 0.15)")
        side = QVBoxLayout(sc)
        side.setContentsMargins(20, 20, 20, 20)
        side.setSpacing(10)

        # Huge Vibrant Chord Display
        self.chord_label = QLabel("—")
        self.chord_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.chord_label.setFont(QFont("Inter", 54, QFont.Weight.ExtraBold))
        self.chord_label.setStyleSheet("color: #FFFFFF; letter-spacing: 1px;")
        self._glow = QGraphicsDropShadowEffect()
        self._glow.setBlurRadius(42)
        self._glow.setColor(QColor(ACCENT_CYAN))
        self._glow.setOffset(0, 0)
        self.chord_label.setGraphicsEffect(self._glow)
        side.addWidget(self.chord_label)

        # Note badges row
        self.notes_row = QHBoxLayout()
        self.notes_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.notes_row.setSpacing(6)
        side.addLayout(self.notes_row)

        # Auto-chord vocal tracking info
        self.auto_info = QLabel("")
        self.auto_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.auto_info.setFont(QFont("Inter", 10, QFont.Weight.DemiBold))
        self.auto_info.setStyleSheet(f"color:{ACCENT_MINT};")
        self.auto_info.setWordWrap(True)
        self.auto_info.hide()
        side.addWidget(self.auto_info)

        # Hand status indicators
        hrow = QHBoxLayout()
        hrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hrow.setSpacing(12)
        self.lh_dot = self._make_dot("L")
        self.rh_dot = self._make_dot("R")
        hrow.addWidget(self.lh_dot)
        hrow.addWidget(self.rh_dot)
        side.addLayout(hrow)

        side.addSpacerItem(QSpacerItem(0, 4))

        # ── Controls ───────────────────────────────────────────────────
        ctrl = QVBoxLayout()
        ctrl.setSpacing(7)

        # 3-Range Octave System (LOW = Oct 2, MID = Oct 3, HIGH = Oct 4)
        oct_box = QHBoxLayout(); oct_box.setSpacing(5)
        oct_title = QLabel("OCTAVE")
        oct_title.setFont(QFont("Inter", 9, QFont.Weight.Bold))
        oct_title.setStyleSheet(f"color:{TEXT_DIM}; letter-spacing: 0.5px;")
        oct_box.addWidget(oct_title)

        self.btn_oct_low = self._btn("LOW")
        self.btn_oct_low.clicked.connect(lambda: self._set_octave(2))
        self.btn_oct_mid = self._btn("MIDDLE")
        self.btn_oct_mid.setStyleSheet(_BTN_ACTIVE)
        self.btn_oct_mid.clicked.connect(lambda: self._set_octave(3))
        self.btn_oct_high = self._btn("HIGH")
        self.btn_oct_high.clicked.connect(lambda: self._set_octave(4))

        oct_box.addWidget(self.btn_oct_low)
        oct_box.addWidget(self.btn_oct_mid)
        oct_box.addWidget(self.btn_oct_high)
        ctrl.addLayout(oct_box)

        # Independent Semitone Transpose
        r2 = QHBoxLayout(); r2.setSpacing(6)
        b3 = self._btn("- SEMI"); b3.clicked.connect(lambda: self._chg_trans(-1))
        self.semi_lbl = QLabel("0")
        self.semi_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.semi_lbl.setFont(QFont("Inter", 11, QFont.Weight.Bold))
        b4 = self._btn("+ SEMI"); b4.clicked.connect(lambda: self._chg_trans(1))
        r2.addWidget(b3); r2.addWidget(self.semi_lbl); r2.addWidget(b4)
        ctrl.addLayout(r2)

        # Master Volume Slider
        vol_box = QVBoxLayout()
        vol_box.setSpacing(2)
        self.vol_lbl = QLabel(f"VOLUME: {int((self.volume_level/127.0)*100)}%")
        self.vol_lbl.setFont(QFont("Inter", 9, QFont.Weight.Bold))
        self.vol_lbl.setStyleSheet(f"color:{TEXT_DIM}; letter-spacing: 0.5px;")
        vol_box.addWidget(self.vol_lbl)

        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 127)
        self.vol_slider.setValue(self.volume_level)
        self.vol_slider.setStyleSheet(_SLIDER)
        self.vol_slider.valueChanged.connect(self._on_vol_slider_changed)
        vol_box.addWidget(self.vol_slider)
        ctrl.addLayout(vol_box)

        # Arpeggio Speed Slider (BPM)
        speed_box = QVBoxLayout()
        speed_box.setSpacing(2)
        self.speed_lbl = QLabel(f"SPEED: {self.bpm_val} BPM")
        self.speed_lbl.setFont(QFont("Inter", 9, QFont.Weight.Bold))
        self.speed_lbl.setStyleSheet(f"color:{TEXT_DIM}; letter-spacing: 0.5px;")
        speed_box.addWidget(self.speed_lbl)

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(60, 200)
        self.speed_slider.setValue(self.bpm_val)
        self.speed_slider.setStyleSheet(_SLIDER)
        self.speed_slider.valueChanged.connect(self._on_speed_slider_changed)
        speed_box.addWidget(self.speed_slider)
        ctrl.addLayout(speed_box)

        # Sustain Pedal Toggle & Inversion Row
        trow = QHBoxLayout(); trow.setSpacing(6)
        self.sustain_btn = self._btn("SUSTAIN: ON")
        self.sustain_btn.setStyleSheet(_BTN_ACTIVE)
        self.sustain_btn.clicked.connect(self._toggle_sustain)
        trow.addWidget(self.sustain_btn)

        self.inv_btn = self._btn("INVERSION (0)")
        self.inv_btn.clicked.connect(self._toggle_inv)
        trow.addWidget(self.inv_btn)
        ctrl.addLayout(trow)

        # Arpeggio Pattern Selection
        ar = QHBoxLayout(); ar.setSpacing(8)
        al = QLabel("ARPEGGIO")
        al.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        al.setStyleSheet(f"color:{TEXT_DIM}; letter-spacing: 1px;")
        ar.addWidget(al)
        self.arp_combo = QComboBox()
        self.arp_combo.addItems(["Off", "Up/Down", "Up", "Down", "Random", "Broken"])
        self.arp_combo.setStyleSheet(_COMBO)
        self.arp_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.arp_combo.currentTextChanged.connect(self.audio.set_arp_pattern)
        ar.addWidget(self.arp_combo, 1)
        ctrl.addLayout(ar)

        # Simple Neutral Stop Button (No harsh red)
        bp = QPushButton("STOP ALL")
        bp.setStyleSheet(_BTN_STOP)
        bp.setCursor(Qt.CursorShape.PointingHandCursor)
        bp.clicked.connect(self.audio.panic)
        ctrl.addWidget(bp)

        side.addLayout(ctrl)
        body.addWidget(sc, 40)

        # ── Piano Keyboard Widget ──────────────────────────────────────
        self.piano = PianoWidget(
            start_octave=max(1, self.current_octave - 1), num_octaves=4
        )
        self.piano.setMaximumHeight(135)
        root_lay.addWidget(self.piano)

    # ── Helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _btn(text):
        b = QPushButton(text)
        b.setStyleSheet(_BTN)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def _make_dot(self, label):
        d = QLabel(label)
        d.setFixedSize(32, 32)
        d.setAlignment(Qt.AlignmentFlag.AlignCenter)
        d.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        self._dot_style(d, False)
        return d

    @staticmethod
    def _dot_style(lbl, on):
        c = ACCENT_MINT if on else "#FF3B6B"
        bg = "rgba(0, 255, 136, 0.14)" if on else "rgba(255, 59, 107, 0.10)"
        lbl.setStyleSheet(f"""
            QLabel {{
                background:{bg}; color:{c};
                border:2px solid {c}; border-radius:16px;
                font-weight:bold;
            }}
        """)

    # ── Callbacks ──────────────────────────────────────────────────────

    def _open_gesture_guide(self):
        guide = GestureGuideDialog(self)
        guide.exec()

    def _set_octave(self, oct_val):
        self.current_octave = oct_val
        for btn, val in [(self.btn_oct_low, 2), (self.btn_oct_mid, 3), (self.btn_oct_high, 4)]:
            btn.setStyleSheet(_BTN_ACTIVE if val == oct_val else _BTN)
        self.piano.start_octave = max(1, self.current_octave - 1)
        self.piano.update()

    def _chg_trans(self, d):
        self.transpose = max(-12, min(12, self.transpose + d))
        self.audio.set_transpose(self.transpose)
        s = f"+{self.transpose}" if self.transpose > 0 else str(self.transpose)
        self.semi_lbl.setText(s if self.transpose else "0")
        self.transpose_lbl.setText(
            f"TRANSPOSE: {s}" if self.transpose else "TRANSPOSE: 0"
        )

    def _on_vol_slider_changed(self, val):
        self.volume_level = val
        self.audio.set_volume(val)
        pct = int((val / 127.0) * 100)
        self.vol_lbl.setText(f"VOLUME: {pct}%")

    def _on_speed_slider_changed(self, val):
        self.bpm_val = val
        self.audio.set_bpm(val)
        self.speed_lbl.setText(f"SPEED: {val} BPM")

    def _toggle_sustain(self):
        self.sustain_enabled = not self.sustain_enabled
        self.audio.set_sustain(self.sustain_enabled)
        self.sustain_btn.setText(f"SUSTAIN: {'ON' if self.sustain_enabled else 'OFF'}")
        self.sustain_btn.setStyleSheet(_BTN_ACTIVE if self.sustain_enabled else _BTN)

    def _toggle_inv(self):
        self.current_inversion = (self.current_inversion + 1) % 4
        self.inv_btn.setText(f"INVERSION ({self.current_inversion})")
        if self.last_chord_name and self._last_result:
            self._play(self.last_chord_name, self._last_result)

    def _toggle_gesture_mode(self):
        self.gesture_enabled = not self.gesture_enabled
        self.gesture_btn.setText(f"GESTURE: {'ON' if self.gesture_enabled else 'OFF'}")
        self.gesture_btn.setStyleSheet(_BTN_ACTIVE if self.gesture_enabled else _BTN)

        if not self.gesture_enabled:
            self.audio.stop_chord()
            self.last_chord_name = ""
            self._last_result = None
            self.chord_label.setText("—")
            self.piano.update_active_notes([])
            self._clear_badges()
            self._dot_style(self.lh_dot, False)
            self._dot_style(self.rh_dot, False)

    def _toggle_auto_chord(self):
        self.auto_chord_enabled = not self.auto_chord_enabled
        self.auto_btn.setText(f"AUTO CHORD: {'ON' if self.auto_chord_enabled else 'OFF'}")
        self.auto_btn.setStyleSheet(_BTN_ACTIVE if self.auto_chord_enabled else _BTN)

        if self.auto_chord_enabled:
            self.auto_info.show()
            self.auto_info.setText("Listening... Sing a note!")
            if self.pitch_det:
                self.pitch_det.start()
                self._auto_timer.start(150)
        else:
            self.auto_info.hide()
            if self.pitch_det:
                self.pitch_det.stop()
                self._auto_timer.stop()

    # ── Auto-Chord Polling ─────────────────────────────────────────────

    def _poll_pitch(self):
        if not self.auto_chord_enabled or not self.pitch_det:
            return
        state = self.pitch_det.get_state()

        if state["confidence"] < 0.6:
            self.auto_info.setText("Listening... Sing a note!")
            return

        root = state["chord_root"]
        quality = state["chord_quality"]
        key = state["key"]
        scale = state["scale"]
        note = state["note"]
        freq = state["freq"]
        vocal_bpm = state.get("bpm", 110)

        # Auto Sync arpeggio & progression tempo to singer's vocal BPM
        if abs(vocal_bpm - self.bpm_val) > 2:
            self.bpm_val = vocal_bpm
            self.speed_slider.setValue(vocal_bpm)
            self.audio.set_bpm(vocal_bpm)
            self.speed_lbl.setText(f"SPEED: {vocal_bpm} BPM (VOCAL SYNC)")

        self.auto_info.setText(
            f"Vocal Pitch: {note} ({freq:.0f} Hz)\n"
            f"Key: {key} {scale} | Vocal Tempo: {vocal_bpm} BPM\n"
            f"ML Progression: {root} {quality}"
        )

        chord_name = self.theory.get_chord_display_name(root, quality)
        if chord_name and chord_name != self.last_chord_name:
            midi = self.theory.build_chord(
                root, quality, self.current_octave, self.current_inversion
            )
            if midi:
                self.audio.play_chord(midi, 100)
                self.piano.update_active_notes(midi)
                self.last_chord_name = chord_name
                self.chord_label.setText(chord_name)
                self._glow.setBlurRadius(55)
                QTimer.singleShot(180, lambda: self._glow.setBlurRadius(42))
                names = self.theory.get_note_names(midi)
                self._show_badges(names)

    # ── Frame Slot ─────────────────────────────────────────────────────

    @pyqtSlot(list, np.ndarray)
    def on_frame_processed(self, hands_data, draw_frame):
        rgb = cv2.cvtColor(draw_frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        self.video_label.setPixmap(
            QPixmap.fromImage(qimg).scaled(
                self.video_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

        # If gesture mode is OFF, do not process hand gestures for chord control!
        if not self.gesture_enabled:
            return

        lh = any(hd.get("handedness") == "Right" for hd in hands_data)
        rh = any(hd.get("handedness") == "Left"  for hd in hands_data)
        self._dot_style(self.lh_dot, lh)
        self._dot_style(self.rh_dot, rh)

        raw = self.recognizer.recognize(hands_data)
        result = self.smoother.smooth(raw)

        has = (result and result.root_note and result.chord_quality
               and result.chord_quality != "Mute")

        if has:
            name = self.theory.get_chord_display_name(
                result.root_note, result.chord_quality
            )
            if name != self.last_chord_name:
                self._play(name, result)
        else:
            if self.last_chord_name:
                self.audio.stop_chord()
                self.last_chord_name = ""
                self._last_result = None
                self.chord_label.setText("—")
                self.piano.update_active_notes([])
                self._clear_badges()

    # ── Play ───────────────────────────────────────────────────────────

    def _play(self, name, result):
        self.last_chord_name = name
        self._last_result = result
        self.chord_label.setText(name)
        self._glow.setBlurRadius(55)
        QTimer.singleShot(180, lambda: self._glow.setBlurRadius(42))

        midi = self.theory.build_chord(
            result.root_note, result.chord_quality,
            self.current_octave, self.current_inversion,
        )
        if midi:
            self.audio.play_chord(midi, 100)
            self.piano.update_active_notes(midi)
            names = self.theory.get_note_names(midi)
            self._show_badges(names)

    # ── Note Badges ────────────────────────────────────────────────────

    def _show_badges(self, note_names):
        self._clear_badges()
        from music_theory import NOTE_NAMES as _NN
        for n in note_names:
            try:
                idx = _NN.index(n)
            except ValueError:
                idx = 0
            c = NOTE_COLOURS[idx % 12]
            b = QLabel(n)
            b.setAlignment(Qt.AlignmentFlag.AlignCenter)
            b.setFont(QFont("Inter", 11, QFont.Weight.Bold))
            b.setFixedHeight(26)
            b.setStyleSheet(f"""
                background:{c}; color:#050711;
                border-radius:13px; padding:2px 12px;
            """)
            self.notes_row.addWidget(b)

    def _clear_badges(self):
        while self.notes_row.count():
            it = self.notes_row.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

    # ── Close Event ────────────────────────────────────────────────────

    def closeEvent(self, event):
        self.camera.stop()
        self.audio.close()
        if self.pitch_det:
            self.pitch_det.stop()
        super().closeEvent(event)
