"""
Всплывающая реклама - игровая декорация
"""
import random
from pathlib import Path

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QFont

from core.theme import BG_PANEL, TEXT_PRIMARY, BORDER

ROOT = Path(__file__).parent.parent.parent
ADS_DIR = ROOT / "data" / "ads"


class AdPopup(QWidget):
    """Одно окно рекламы"""

    closed = pyqtSignal(object)  # сигнал при закрытии крестиком
    clicked = pyqtSignal(object)  # сигнал при клике по рекламе (не крестик)

    def __init__(self, image_path: Path, parent=None):
        super().__init__(parent)
        self.image_path = image_path

        # Флаги
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Рамка окна
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a1a;
                border: 2px solid #444444;
            }
        """)
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)

        # Серая полоса заголовка (как в Windows)
        title_bar = QWidget()
        title_bar.setFixedHeight(30)
        title_bar.setStyleSheet("background-color: #2d2d2d; border-bottom: 1px solid #1a1a1a;")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(4, 2, 4, 2)
        title_layout.setSpacing(0)

        # Пустое место слева
        title_layout.addStretch()

        # Крестик в квадратике справа - чёткий и контрастный
        close_btn = QPushButton("X")
        close_btn.setFixedSize(26, 26)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #c42b1c;
                color: #ffffff;
                border: none;
                border-radius: 3px;
                font-size: 14px;
                font-weight: bold;
                font-family: Arial;
            }
            QPushButton:hover {
                background-color: #e81123;
            }
            QPushButton:pressed {
                background-color: #8b1a10;
            }
        """)
        close_btn.clicked.connect(self._on_close_clicked)
        title_layout.addWidget(close_btn)

        frame_layout.addWidget(title_bar)

        # Картинка
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("background-color: #000000;")
        self.image_label.mousePressEvent = self._on_image_clicked

        # Загружаем картинку
        pixmap = QPixmap(str(self.image_path))
        if not pixmap.isNull():
            self.original_pixmap = pixmap
            self.image_label.setPixmap(pixmap)
        else:
            self.original_pixmap = None
            self.image_label.setText("Image not found")
            self.image_label.setStyleSheet("background-color: #000000; color: #666666; font-size: 14px;")

        frame_layout.addWidget(self.image_label)
        layout.addWidget(frame)

    def set_size_for_parent(self, parent_size: QSize):
        """Устанавливает размер ~1/18 от родителя, сохраняя пропорции картинки"""
        if not self.original_pixmap:
            self.setFixedSize(150, 130)
            return

        # Целевая площадь - 1/18 от родителя (ещё в 1.5 раза меньше)
        parent_area = parent_size.width() * parent_size.height()
        target_area = parent_area / 18

        # Пропорции картинки
        img_w = self.original_pixmap.width()
        img_h = self.original_pixmap.height()
        aspect = img_w / img_h if img_h > 0 else 1

        # Вычисляем размеры из площади и пропорций
        import math
        target_w = int(math.sqrt(target_area * aspect))
        target_h = int(math.sqrt(target_area / aspect))

        # Ограничения
        target_w = max(150, min(target_w, parent_size.width() - 50))
        target_h = max(120, min(target_h, parent_size.height() - 50))

        # Масштабируем картинку
        scaled = self.original_pixmap.scaled(
            target_w, target_h - 30,  # -30 для title bar
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.image_label.setPixmap(scaled)

        # Размер окна = картинка + title bar
        self.setFixedSize(scaled.width() + 4, scaled.height() + 30 + 4)  # +4 для border

    def _on_close_clicked(self):
        """Клик по крестику"""
        self.closed.emit(self)

    def _on_image_clicked(self, event):
        """Клик по картинке"""
        self.clicked.emit(self)


def get_random_ad_image() -> Path | None:
    """Возвращает случайную картинку из папки ads или None"""
    if not ADS_DIR.exists():
        return None

    extensions = ['*.png', '*.jpg', '*.jpeg', '*.webp']
    images = []
    for ext in extensions:
        images.extend(ADS_DIR.glob(ext))

    if not images:
        return None

    return random.choice(images)
