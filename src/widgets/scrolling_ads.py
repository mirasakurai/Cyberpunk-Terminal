from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor, QFont
from pathlib import Path
from core.theme import BG_PANEL, ACCENT_CYAN

ROOT = Path(__file__).parent.parent.parent


class ScrollingAds(QWidget):
    """Бегущая строка с рекламой в header"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(45)
        self.setMaximumHeight(80)

        # Загружаем рекламные тексты из файла и создаем бесконечный поток
        self.ads_text = self._load_ads()

        self.scroll_x = 0
        self.scroll_speed = 4  # пиксели за кадр
        self.text_width = 0
        self.font_size = 18

        # Таймер для анимации
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_scroll)

        # Запускаем только если есть текст
        if self.ads_text:
            self.timer.start(50)  # 50ms между кадрами
        else:
            self.hide()

    def _load_ads(self):
        """Загружает объявления из TXT файла и создает бесконечный поток"""
        ads_file = ROOT / "data" / "ads.txt"

        if ads_file.exists():
            try:
                with open(ads_file, 'r', encoding='utf-8') as f:
                    # Читаем строки, убираем пустые и пробелы в начале/конце
                    ads = [line.strip() for line in f.readlines() if line.strip()]
                    if ads:
                        # Соединяем все объявления в один бесконечный поток
                        separator = "    ●    "
                        combined_text = separator.join(ads)
                        # Добавляем разделитель в начало и конец для циклического потока
                        return combined_text + separator
            except Exception as e:
                print(f"[ScrollingAds] Error loading ads: {e}")

        # Если файла нет или он пуст - пустая строка
        return ""

    def _update_scroll(self):
        self.scroll_x -= self.scroll_speed

        # Когда текст полностью уходит влево, начинаем заново (бесконечный цикл)
        if self.scroll_x < -self.text_width:
            self.scroll_x = self.width()

        self.update()

    def paintEvent(self, event):
        if not self.ads_text:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Фон
        painter.fillRect(self.rect(), QColor(BG_PANEL))

        # Шрифт
        font = QFont()
        font.setPixelSize(self.font_size)
        font.setBold(False)
        painter.setFont(font)

        # Вычисляем ширину текста при первом рисовании
        metrics = painter.fontMetrics()
        self.text_width = metrics.horizontalAdvance(self.ads_text)

        # Цвет текста
        painter.setPen(QColor(ACCENT_CYAN))

        # Рисуем текст с прокруткой
        y = (self.height() - metrics.height()) // 2 + metrics.ascent()
        painter.drawText(int(self.scroll_x), y, self.ads_text)

        # Рисуем текст еще раз справа для бесконечного эффекта
        if self.scroll_x + self.text_width < self.width():
            painter.drawText(int(self.scroll_x + self.text_width), y, self.ads_text)

        painter.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Сбрасываем скролл при изменении размера
        self.scroll_x = self.width()

    def reload_ads(self):
        """Перезагрузить объявления из файла"""
        self.ads_text = self._load_ads()
        self.scroll_x = self.width()

        if self.ads_text and not self.timer.isActive():
            self.timer.start(50)
            self.show()
        elif not self.ads_text:
            self.timer.stop()
            self.hide()
