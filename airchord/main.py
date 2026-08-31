"""Entry point for AirChord."""
import sys
from PyQt6.QtWidgets import QApplication
from ui import MainWindow
from audio_engine import AudioEngine
from camera import CameraThread
from hand_detector import HandDetector
import gesture_recognizer as recognizer
from gesture_smoothing import GestureSmoother
import music_theory
from pitch_detector import PitchDetector

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    audio = AudioEngine()
    detector = HandDetector()
    camera = CameraThread(detector)
    smoother = GestureSmoother()
    pitch_detector = PitchDetector()
    
    window = MainWindow(
        audio_engine=audio,
        camera_thread=camera,
        hand_detector=detector,
        gesture_recognizer=recognizer,
        gesture_smoother=smoother,
        music_theory=music_theory,
        pitch_detector=pitch_detector,
    )
    
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
