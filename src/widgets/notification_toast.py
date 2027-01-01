"""
Уведомление в стиле Discord
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QGraphicsOpacityEffect
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont


class NotificationToast(QWidget):
    """Уведомление в правом нижнем углу"""

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.text = text

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Карточка
        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: #2f3136;
                border-radius: 8px;
                border: 1px solid #202225;
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 18, 24, 18)
        card_layout.setSpacing(12)

        # Заголовок (увеличен в 1.5 раза)
        title = QLabel("Система безопасности")
        title.setStyleSheet("color: #43b581; font-size: 20px; font-weight: bold; background: transparent; border: none;")
        card_layout.addWidget(title)

        # Текст (увеличен в 1.5 раза)
        message = QLabel(self.text)
        message.setWordWrap(True)
        message.setStyleSheet("color: #dcddde; font-size: 18px; background: transparent; border: none;")
        message.setMaximumWidth(420)
        card_layout.addWidget(message)

        layout.addWidget(card)

        # Эффект прозрачности для анимации
        self.opacity_effect = QGraphicsOpacityEffect()
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(1.0)

        # Подстраиваем размер под контент
        self.adjustSize()
        self.setFixedWidth(480)

    def show_at_bottom_right(self, parent_geometry):
        """Показывает уведомление в правом нижнем углу"""
        margin = 20
        x = parent_geometry.x() + parent_geometry.width() - self.width() - margin
        y = parent_geometry.y() + parent_geometry.height() - self.height() - margin
        self.move(x, y)
        self.show()
        self.raise_()

        # Таймер на 5 секунд, потом исчезновение
        QTimer.singleShot(5000, self._start_fade_out)

    def _start_fade_out(self):
        """Начинает плавное исчезновение"""
        self.fade_anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_anim.setDuration(500)
        self.fade_anim.setStartValue(1.0)
        self.fade_anim.setEndValue(0.0)
        self.fade_anim.setEasingCurve(QEasingCurve.Type.InQuad)
        self.fade_anim.finished.connect(self._on_fade_finished)
        self.fade_anim.start()

    def _on_fade_finished(self):
        """После исчезновения удаляем виджет"""
        self.hide()
        self.deleteLater()
