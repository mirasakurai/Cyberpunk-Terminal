import random
from pathlib import Path

from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer, QUrl, QRect
from PyQt6.QtGui import QPainter, QPixmap, QColor, QPen
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput

ROOT = Path(__file__).parent.parent.parent


class GlitchOverlay(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self._active = False
        self._phase = 0
        self._frame = 0
        self._base_pixmap = None

        self._render_timer = QTimer()
        self._render_timer.timeout.connect(self._render_frame)
        self._phase_timer = QTimer()
        self._phase_timer.setSingleShot(True)
        self._phase_timer.timeout.connect(self._next_phase)

        self._audio_player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._audio_player.setAudioOutput(self._audio_output)
        self._audio_output.setVolume(0.7)

        self._slices = []
        self._shake_x = 0
        self._shake_y = 0
        self._scanline_y = 0

        # Для цепочки глитчей
        self._repeat_count = 0
        self._on_complete_callback = None

    def start_glitch(self, repeat=1, on_complete=None):
        """
        Запускает глитч-эффект.
        repeat: сколько раз повторить глитч подряд (слитно)
        on_complete: callback после завершения всех повторов
        """
        if self._active:
            return

        self._repeat_count = repeat
        self._on_complete_callback = on_complete
        self._active = True
        self._frame = 0

        if self.parent():
            self._base_pixmap = self.parent().grab()
        else:
            self._base_pixmap = QPixmap(self.size())
            self._base_pixmap.fill(Qt.GlobalColor.black)

        self.setGeometry(self.parent().rect() if self.parent() else self.geometry())
        self.show()
        self.raise_()

        sound_path = ROOT / "data" / "music" / "interference-high-short.mp3"
        if sound_path.exists():
            self._audio_player.setSource(QUrl.fromLocalFile(str(sound_path)))
            self._audio_player.play()

        self._phase = 1
        self._render_timer.start(50)
        self._phase_timer.start(700)

    def stop_glitch(self):
        self._active = False
        self._phase = 0
        self._render_timer.stop()
        self._phase_timer.stop()
        self._audio_player.stop()
        self.hide()

    def _next_phase(self):
        if self._phase == 1:
            self._phase = 2
            self._phase_timer.start(2000)
        elif self._phase == 2:
            self._phase = 3
            self._phase_timer.start(600)
        elif self._phase == 3:
            self._repeat_count -= 1
            if self._repeat_count > 0:
                # Ещё есть повторы — сразу начинаем новый цикл без остановки
                self._phase = 1
                self._phase_timer.start(700)
                # Обновляем скриншот для следующего глитча
                if self.parent():
                    self._base_pixmap = self.parent().grab()
            else:
                # Все повторы завершены
                callback = self._on_complete_callback
                self.stop_glitch()
                if callback:
                    callback()

    def _render_frame(self):
        self._frame += 1
        self._update_params()
        self.update()

    def _update_params(self):
        if self._phase == 1:
            self._shake_x = random.choice([0, 0, 0, 1, -1])
            self._shake_y = random.choice([0, 0, 0, 1])
            self._slices = self._generate_slices(2, 5, 15)
        elif self._phase == 2:
            self._shake_x = random.randint(-4, 4)
            self._shake_y = random.randint(-2, 2)
            self._slices = self._generate_slices(5, 10, 60)
        elif self._phase == 3:
            self._shake_x = random.choice([0, 0, 1, -1])
            self._shake_y = 0
            self._slices = self._generate_slices(2, 4, 20)

        self._scanline_y = (self._scanline_y + 3) % max(1, self.height())

    def _generate_slices(self, min_count, max_count, max_offset):
        if not self._base_pixmap:
            return []

        h = self._base_pixmap.height()
        count = random.randint(min_count, max_count)
        slices = []

        for _ in range(count):
            y = random.randint(0, h - 1)
            height = random.randint(3, 25)
            offset = random.randint(-max_offset, max_offset)
            slices.append((y, height, offset))

        return slices

    def paintEvent(self, event):
        if not self._active or not self._base_pixmap:
            return

        painter = QPainter(self)
        w, h = self.width(), self.height()

        painter.drawPixmap(self._shake_x, self._shake_y, self._base_pixmap)

        for slice_y, slice_h, offset in self._slices:
            if offset == 0:
                continue
            src_rect = QRect(0, slice_y, w, slice_h)
            strip = self._base_pixmap.copy(src_rect)
            painter.drawPixmap(offset + self._shake_x, slice_y + self._shake_y, strip)

        if self._phase == 2:
            painter.fillRect(0, 0, 4, h, QColor(255, 0, 0, 25))
            painter.fillRect(w - 4, 0, 4, h, QColor(0, 255, 255, 25))

        painter.setPen(QPen(QColor(0, 0, 0, 20), 1))
        for y in range(0, h, 4):
            painter.drawLine(0, y, w, y)

        if self._phase >= 2:
            painter.setPen(QPen(QColor(170, 207, 209, 40), 2))
            painter.drawLine(0, self._scanline_y, w, self._scanline_y)

        if self._phase == 2:
            for _ in range(15):
                x = random.randint(0, w - 1)
                y = random.randint(0, h - 1)
                painter.fillRect(x, y, 2, 2, QColor(255, 255, 255, 30))

        if self._phase == 2 and random.random() < 0.3:
            for _ in range(random.randint(1, 3)):
                bx = random.randint(0, w - 50)
                by = random.randint(0, h - 20)
                bw = random.randint(20, 70)
                bh = random.randint(5, 15)
                color = random.choice([
                    QColor(170, 207, 209, 100),
                    QColor(255, 0, 100, 70),
                    QColor(0, 0, 0, 120),
                ])
                painter.fillRect(bx, by, bw, bh, color)

        painter.end()
