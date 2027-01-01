"""
Менеджер всплывающей рекламы
"""
import random
import json
from pathlib import Path
from typing import List

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from .ad_popup import AdPopup, get_random_ad_image
from .notification_toast import NotificationToast

ROOT = Path(__file__).parent.parent.parent


def _load_config():
    """Загружает конфиг"""
    config_path = ROOT / "data" / "config.json"
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}


class AdManager(QObject):
    """Управляет показом рекламы"""

    # Сигналы
    ads_blocking = pyqtSignal(bool)  # True когда реклама блокирует, False когда нет

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.config = _load_config()

        # Список открытых реклам
        self.open_ads: List[AdPopup] = []

        # Состояние
        self.is_glitching = False
        self.glitch_count = 0

        # Таймер показа рекламы
        self.ad_timer = QTimer()
        self.ad_timer.timeout.connect(self._on_ad_timer)

        # Запускаем если включено
        if self.config.get("ads_enabled", False):
            interval_str = self.config.get("ads_interval", "5m")
            interval_ms = self._parse_interval(interval_str)
            self.ad_timer.start(interval_ms)

    def _parse_interval(self, interval_str: str) -> int:
        """Парсит интервал вида '5m' или '30s' в миллисекунды"""
        interval_str = str(interval_str).strip().lower()
        try:
            if interval_str.endswith('s'):
                return int(interval_str[:-1]) * 1000
            elif interval_str.endswith('m'):
                return int(interval_str[:-1]) * 60 * 1000
            else:
                # По умолчанию считаем минутами
                return int(interval_str) * 60 * 1000
        except ValueError:
            return 5 * 60 * 1000

    def _on_ad_timer(self):
        """Срабатывает по таймеру"""
        # Не показываем во время глитча
        if self.is_glitching:
            return

        self._show_ad()

    def _show_ad(self):
        """Показывает новую рекламу"""
        image_path = get_random_ad_image()
        if not image_path:
            return

        try:
            ad = AdPopup(image_path, self.main_window)
            ad.closed.connect(self._on_ad_closed)
            ad.clicked.connect(self._on_ad_clicked)

            # Размер от окна
            ad.set_size_for_parent(self.main_window.size())

            # Случайная позиция внутри окна
            parent_rect = self.main_window.rect()
            max_x = parent_rect.width() - ad.width()
            max_y = parent_rect.height() - ad.height()

            if max_x > 0 and max_y > 0:
                x = random.randint(0, max_x)
                y = random.randint(0, max_y)
            else:
                x, y = 50, 50

            # Переводим в глобальные координаты
            global_pos = self.main_window.mapToGlobal(self.main_window.rect().topLeft())
            ad.move(global_pos.x() + x, global_pos.y() + y)

            ad.show()
            ad.raise_()

            self.open_ads.append(ad)
            self.ads_blocking.emit(True)

        except:
            pass

    def _on_ad_closed(self, ad: AdPopup):
        """Реклама закрыта крестиком"""
        if ad in self.open_ads:
            self.open_ads.remove(ad)
        ad.hide()
        ad.deleteLater()

        # Если все закрыты - разблокируем
        if not self.open_ads:
            self.ads_blocking.emit(False)

    def _on_ad_clicked(self, ad: AdPopup):
        """Клик по рекламе (не крестик)"""
        # Игнорируем во время глитча
        if self.is_glitching:
            return

        self.is_glitching = True

        # Запускаем 2 глитча подряд слитно
        if hasattr(self.main_window, 'glitch_overlay'):
            self.main_window.glitch_overlay.start_glitch(
                repeat=2,
                on_complete=self._on_all_glitches_done
            )

    def _on_all_glitches_done(self):
        """Все глитчи завершены"""
        self.is_glitching = False
        self.glitch_count = 0

        # Закрываем все рекламы
        for ad in self.open_ads[:]:
            ad.hide()
            ad.deleteLater()
        self.open_ads.clear()

        self.ads_blocking.emit(False)

        # Показываем уведомление
        self._show_notification()

    def _show_notification(self):
        """Показывает уведомление об антивирусе"""
        text = "Ваш антивирус перехватил демона и обезвредил его. Пожалуйста, больше так не поступайте. Спасибо."
        toast = NotificationToast(text, self.main_window)
        toast.show_at_bottom_right(self.main_window.geometry())

    def stop(self):
        """Останавливает менеджер"""
        self.ad_timer.stop()
        for ad in self.open_ads[:]:
            ad.hide()
            ad.deleteLater()
        self.open_ads.clear()
