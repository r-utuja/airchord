import sys
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QLinearGradient

class PianoWidget(QWidget):
    def __init__(self, parent=None, start_octave=3, num_octaves=3):
        super().__init__(parent)
        self.start_octave = start_octave
        self.num_octaves = num_octaves
        self.setMinimumHeight(150)
        
        self.active_notes = set()
        self.key_glows = {} # midi_note -> alpha (0-255)
        
        self.fade_timer = QTimer(self)
        self.fade_timer.timeout.connect(self.update_fades)
        self.fade_timer.start(30) # ~30fps for fading
        
        self.white_keys_pattern = [0, 2, 4, 5, 7, 9, 11]
        self.black_keys_pattern = [1, 3, 6, 8, 10]
        
    def update_active_notes(self, midi_notes):
        self.active_notes = set(midi_notes)
        for note in midi_notes:
            self.key_glows[note] = 255
        self.update()
        
    def update_fades(self):
        needs_update = False
        keys_to_remove = []
        for note, alpha in self.key_glows.items():
            if note not in self.active_notes:
                new_alpha = max(0, alpha - 15)
                self.key_glows[note] = new_alpha
                needs_update = True
                if new_alpha == 0:
                    keys_to_remove.append(note)
        
        for note in keys_to_remove:
            del self.key_glows[note]
            
        if needs_update:
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        rect = self.rect()
        total_white_keys = 7 * self.num_octaves
        key_width = rect.width() / total_white_keys if total_white_keys > 0 else 0
        key_height = rect.height()
        
        # Draw white keys
        for oct in range(self.num_octaves):
            for i, offset in enumerate(self.white_keys_pattern):
                midi_note = (self.start_octave + oct + 1) * 12 + offset
                x = (oct * 7 + i) * key_width
                k_rect = QRectF(x, 0, key_width, key_height)
                
                # Base gradient for white key
                grad = QLinearGradient(k_rect.topLeft(), k_rect.bottomLeft())
                grad.setColorAt(0.0, QColor(245, 245, 245))
                grad.setColorAt(1.0, QColor(220, 220, 220))
                
                painter.setBrush(QBrush(grad))
                painter.setPen(QPen(QColor(180, 180, 180), 1))
                painter.drawRoundedRect(k_rect, 4, 4)
                
                # Active glow
                alpha = self.key_glows.get(midi_note, 0)
                if alpha > 0:
                    glow_grad = QLinearGradient(k_rect.topLeft(), k_rect.bottomLeft())
                    glow_grad.setColorAt(0.0, QColor(0, 210, 255, int(alpha * 0.1)))
                    glow_grad.setColorAt(1.0, QColor(0, 210, 255, int(alpha * 0.6)))
                    painter.setBrush(QBrush(glow_grad))
                    painter.setPen(QPen(QColor(0, 210, 255, alpha), 2))
                    painter.drawRoundedRect(k_rect, 4, 4)

        # Draw black keys
        black_key_width = key_width * 0.6
        black_key_height = key_height * 0.65
        
        for oct in range(self.num_octaves):
            for i, offset in enumerate(self.white_keys_pattern):
                # Check if there is a black key after this white key
                if offset in [0, 2, 5, 7, 9]:
                    midi_note = (self.start_octave + oct + 1) * 12 + offset + 1
                    x = (oct * 7 + i) * key_width + key_width - black_key_width / 2
                    k_rect = QRectF(x, 0, black_key_width, black_key_height)
                    
                    # Glossy gradient
                    grad = QLinearGradient(k_rect.topLeft(), k_rect.bottomRight())
                    grad.setColorAt(0.0, QColor(60, 60, 60))
                    grad.setColorAt(0.2, QColor(20, 20, 20))
                    grad.setColorAt(1.0, QColor(0, 0, 0))
                    
                    painter.setBrush(QBrush(grad))
                    painter.setPen(QPen(QColor(0, 0, 0), 1))
                    painter.drawRoundedRect(k_rect, 3, 3)
                    
                    # Gloss highlight
                    hl_rect = QRectF(x + 2, 2, black_key_width - 4, black_key_height * 0.9)
                    hl_grad = QLinearGradient(hl_rect.topLeft(), hl_rect.bottomLeft())
                    hl_grad.setColorAt(0.0, QColor(255, 255, 255, 80))
                    hl_grad.setColorAt(0.1, QColor(255, 255, 255, 10))
                    hl_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
                    painter.setBrush(QBrush(hl_grad))
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawRoundedRect(hl_rect, 2, 2)
                    
                    # Active glow
                    alpha = self.key_glows.get(midi_note, 0)
                    if alpha > 0:
                        glow_grad = QLinearGradient(k_rect.topLeft(), k_rect.bottomLeft())
                        glow_grad.setColorAt(0.0, QColor(0, 255, 200, int(alpha * 0.2)))
                        glow_grad.setColorAt(1.0, QColor(0, 255, 200, int(alpha * 0.8)))
                        painter.setBrush(QBrush(glow_grad))
                        painter.setPen(QPen(QColor(0, 255, 200, alpha), 2))
                        painter.drawRoundedRect(k_rect, 3, 3)
                        
        painter.end()
