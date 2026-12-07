"""Проверки реальных виджетов Qt без необходимости открывать окна на рабочем столе."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

# Только тесты используют offscreen. Обычная программа показывает настоящее окно.
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFontMetrics
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from matplotlib.figure import Figure
from PIL import Image
import numpy as np

from lab03.catalog import PLOTS, SOURCES, build_plot, get_plot
from lab03.export import export_path, save_plot
from lab03.window import MainWindow, configure_application


class WindowChecks(unittest.TestCase):
    """Проверяет действия пользователя, сохранность данных и файлов при ошибках."""

    @classmethod
    def setUpClass(cls):
        """Создает один цикл Qt для всего набора проверок."""
        cls.app = QApplication.instance() or QApplication([])
        configure_application(cls.app)

    def test_russian_font_is_available(self):
        """Проверяет, что шрифт окна содержит русские буквы и цифры."""
        metrics = QFontMetrics(self.app.font())
        self.assertTrue(all(metrics.inFontUcs4(ord(letter)) for letter in "ГрафикиЯ123"))

    def setUp(self):
        """Открывает новое окно и временную папку, не затрагивая результаты пользователя."""
        self.temporary = tempfile.TemporaryDirectory(prefix="lab03-test-")
        self.directory = Path(self.temporary.name)
        self.window = MainWindow()
        self.window.last_directory = self.directory / "outputs"
        self.window.resize(1300, 850)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        """Закрывает окно и удаляет временные файлы теста."""
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.temporary.cleanup()

    def test_all_plots_switch_on_one_canvas(self):
        """Все 15 строк должны вызывать нужный график без накопления старых осей."""
        figure = self.window.canvas.figure
        data = self.window.data
        expected_axes = {1: 2, 6: 3, 7: 2, 8: 16}
        for spec in PLOTS:
            with self.subTest(plot=spec.number):
                self.window.plot_list.setCurrentRow(spec.number - 1)
                self.app.processEvents()
                self.window.canvas.draw()
                self.assertIs(self.window.canvas.figure, figure)
                self.assertIs(self.window.data, data)
                self.assertEqual(self.window.current_spec.number, spec.number)
                self.assertEqual(len(figure.axes), expected_axes.get(spec.number, 1))
                self.assertIn(SOURCES[spec.dataset], self.window.source_label.text())
                self.assertIn(spec.note, self.window.description.text())

    def test_keyboard_changes_selection(self):
        """Стрелка вниз в списке должна реально переключить выбранный график."""
        self.window.plot_list.setFocus()
        QTest.keyClick(self.window.plot_list, Qt.Key.Key_Down)
        self.app.processEvents()
        self.assertEqual(self.window.current_spec.number, 2)

    def test_zoom_reset_and_switch_history(self):
        """Проверяет приближение мышью, сброс границ и очистку истории при смене графика."""
        canvas = self.window.canvas
        ax = canvas.figure.axes[0]
        initial = ax.get_xlim()
        self.window.toolbar.zoom()
        bounds = ax.bbox
        ratio = canvas.device_pixel_ratio
        start = QPoint(round((bounds.x0 + bounds.width * 0.2) / ratio),
                       round(canvas.height() - (bounds.y0 + bounds.height * 0.2) / ratio))
        end = QPoint(round((bounds.x0 + bounds.width * 0.7) / ratio),
                     round(canvas.height() - (bounds.y0 + bounds.height * 0.7) / ratio))
        QTest.mousePress(canvas, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(canvas, end)
        QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=end)
        self.app.processEvents()
        zoomed = ax.get_xlim()
        self.assertLess(zoomed[1] - zoomed[0], (initial[1] - initial[0]) * 0.7)
        self.window.toolbar.home()
        np.testing.assert_allclose(ax.get_xlim(), initial)
        self.window.plot_list.setCurrentRow(6)
        self.app.processEvents()
        self.assertEqual(self.window.toolbar.mode.name, "NONE")
        back = next(action for action in self.window.toolbar.actions() if action.text() == "Назад")
        self.assertFalse(back.isEnabled())

    def test_export_png_and_svg_without_changing_view(self):
        """Сохраняет график с цветовой шкалой в двух форматах, сохранив экранный вид."""
        self.window.plot_list.setCurrentRow(6)
        self.app.processEvents()
        figure = self.window.canvas.figure
        size_before = figure.get_size_inches().copy()
        fonts_before = [text.get_fontsize() for text in figure.texts]
        for extension in ("png", "svg"):
            path = self.directory / f"Корреляции с пробелами.{extension}"
            save_plot(self.window.current_spec, self.window.data, figure, path)
            self.assertGreater(path.stat().st_size, 1000)
        with Image.open(self.directory / "Корреляции с пробелами.png") as image:
            self.assertEqual(image.size, (4050, 2550))
        self.assertEqual(ET.parse(self.directory / "Корреляции с пробелами.svg").getroot().tag,
                         "{http://www.w3.org/2000/svg}svg")
        np.testing.assert_allclose(figure.get_size_inches(), size_before)
        self.assertEqual([text.get_fontsize() for text in figure.texts], fonts_before)

    def test_export_preserves_zoom_limits(self):
        """В экспортируемую Figure должны перейти выбранные пользователем границы осей."""
        shown = self.window.canvas.figure
        shown.axes[0].set_xlim(80, 140)
        shown.axes[0].set_ylim(60, 100)
        exported = build_plot(1, self.window.data)
        with patch("lab03.export.build_plot", return_value=exported):
            save_plot(get_plot(1), self.window.data, shown, self.directory / "zoom.svg")
        np.testing.assert_allclose(exported.axes[0].get_xlim(), [80, 140])
        np.testing.assert_allclose(exported.axes[0].get_ylim(), [60, 100])

    def test_failed_export_keeps_existing_file(self):
        """Ошибка отрисовки не должна портить уже сохраненное изображение."""
        path = self.directory / "existing.png"
        path.write_bytes(b"previous result")
        with patch.object(Figure, "savefig", side_effect=OSError("Нет места для записи")):
            with self.assertRaises(OSError):
                save_plot(get_plot(1), self.window.data, self.window.canvas.figure, path)
        self.assertEqual(path.read_bytes(), b"previous result")
        self.assertFalse(list(self.directory.glob(".lab03-*")))

    def test_cancel_save_does_not_write(self):
        """Отмена файлового диалога должна оставить диск без новых изображений."""
        with patch("lab03.window.QFileDialog.getSaveFileName", return_value=("", "")):
            with patch("lab03.window.save_plot") as writer:
                self.window.save_current()
                writer.assert_not_called()

    def test_declined_overwrite_keeps_file(self):
        """Ответ «Нет» при замене существующего файла должен отменять сохранение."""
        path = self.directory / "existing.svg"
        path.write_text("previous result", encoding="utf-8")
        with patch("lab03.window.QFileDialog.getSaveFileName", return_value=(str(path), "SVG (*.svg)")):
            with patch("lab03.window.QMessageBox.question", return_value=QMessageBox.StandardButton.No):
                self.window.save_current()
        self.assertEqual(path.read_text(encoding="utf-8"), "previous result")

    def test_invalid_plot_returns_to_previous(self):
        """Ошибка построения должна восстановить предыдущий рисунок и строку списка."""
        def sometimes_fails(number, *args):
            """Имитирует сбой одного графика, оставляя предыдущий работоспособным."""
            if number == 2:
                raise ValueError("Тестовая ошибка")
            return build_plot(number, *args)

        with patch("lab03.window.build_plot", side_effect=sometimes_fails):
            with patch("lab03.window.QMessageBox.critical") as message:
                self.window.plot_list.setCurrentRow(1)
                message.assert_called_once()
        self.assertEqual(self.window.current_spec.number, 1)
        self.assertEqual(self.window.plot_list.currentRow(), 0)
        self.assertEqual(len(self.window.canvas.figure.axes), 2)

    def test_resizing_scales_labels_and_preserves_aspect(self):
        """Размер окна должен влиять на подписи и пропорциональные размеры полотна."""
        self.window.resize(1000, 680)
        self.app.processEvents()
        small_font = self.window.canvas.figure.texts[0].get_fontsize()
        self.window.resize(1440, 940)
        self.app.processEvents()
        large_font = self.window.canvas.figure.texts[0].get_fontsize()
        self.assertGreater(large_font, small_font)
        actual = self.window.canvas.width() / self.window.canvas.height()
        self.assertAlmostEqual(actual, 13.5 / 8.5, places=2)

    def test_export_extension_rules(self):
        """Формат должен определяться явно и не создавать файл с ложным расширением."""
        self.assertEqual(export_path("Диаграмма", "SVG (*.svg)"), Path("Диаграмма.svg"))
        self.assertEqual(export_path("Диаграмма.PNG", "SVG (*.svg)"), Path("Диаграмма.PNG"))
        with self.assertRaises(ValueError):
            export_path("Диаграмма.pdf", "PNG (*.png)")


if __name__ == "__main__":
    unittest.main()
