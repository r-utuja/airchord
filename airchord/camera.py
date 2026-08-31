"""OpenCV webcam capture in a QThread."""
import cv2
import time
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal
from config import CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FPS

class CameraThread(QThread):
    frame_processed = pyqtSignal(list, np.ndarray)
    error_occurred = pyqtSignal(str)

    def __init__(self, detector):
        super().__init__()
        self.detector = detector
        self.running = False
        self.cap = None

    def run(self):
        self.cap = cv2.VideoCapture(CAMERA_INDEX)
        
        # Try to set resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)

        if not self.cap.isOpened():
            self.error_occurred.emit("Could not open camera.")
            return

        self.running = True
        
        # Desired delay
        target_delay = 1.0 / CAMERA_FPS
        
        while self.running:
            start_time = time.time()
            ret, frame = self.cap.read()
            if ret:
                # Mirror the frame horizontally so it acts like a mirror
                frame = cv2.flip(frame, 1)
                
                # Heavy processing is now done in this background thread!
                hands_data, draw_frame = self.detector.process(frame)
                
                self.frame_processed.emit(hands_data, draw_frame)
            else:
                self.error_occurred.emit("Failed to read frame.")
                break
                
            elapsed = time.time() - start_time
            sleep_time = target_delay - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

        self.cap.release()

    def stop(self):
        self.running = False
        self.wait()
