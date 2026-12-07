"""Проверки данных и результата четвертой лабораторной без открытия окон."""

import csv
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

LAB_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB_DIR))
from price_animation import DATA_FILE, PriceAnimation, load_prices


class AnimationTests(unittest.TestCase):
    """Проверяет исходные цены, порядок показа и файлы для просмотра."""

    def setUp(self):
        """Читает исходные строки для проверок с ошибками в таблице."""
        with DATA_FILE.open(encoding="utf-8", newline="") as source:
            self.rows = list(csv.reader(source))

    def write_csv(self, directory, rows):
        """Записывает измененные строки во временный CSV, не трогая датасет."""
        path = Path(directory) / "prices.csv"
        with path.open("w", encoding="utf-8", newline="") as target:
            csv.writer(target).writerows(rows)
        return path

    def test_source_values(self):
        """Сверяет все 48 цен с учебной таблицей, а не только число строк."""
        months, prices = load_prices()
        self.assertEqual(len(months), 12)
        self.assertEqual((months[0], months[-1]), ("Январь", "Декабрь"))
        expected = [
            [10, 12, 14, 13, 14, 14, 12, 10, 16, 13, 17, 13],
            [20, 22, 25, 24, 25, 25, 21, 18, 24, 21, 25, 23],
            [15, 12, 9, 10, 9, 9, 12, 14, 9, 9, 7, 10],
            [25, 26, 26, 25, 24, 23, 24, 23, 22, 23, 25, 24],
        ]
        self.assertEqual(prices, expected)

    def test_invalid_columns(self):
        """Проверяет, что ошибка в заголовке не превращается в неверный график."""
        with tempfile.TemporaryDirectory() as directory:
            self.rows[0][2] = "wrong"
            path = self.write_csv(directory, self.rows)
            with self.assertRaisesRegex(ValueError, "столбца цен"):
                load_prices(path)

    def test_missing_or_unordered_month(self):
        """Проверяет отсутствие месяца и перестановку строк."""
        missing_month = self.rows[:-1]
        swapped_months = [self.rows[0], self.rows[2], self.rows[1], *self.rows[3:]]
        for rows in (missing_month, swapped_months):
            with self.subTest(rows=len(rows)), tempfile.TemporaryDirectory() as directory:
                path = self.write_csv(directory, rows)
                with self.assertRaises(ValueError):
                    load_prices(path)

    def test_invalid_prices(self):
        """Проверяет пропуски, текст, бесконечность и отрицательные цены."""
        for value in ("", "текст", "nan", "inf", "-1"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                self.rows[1][2] = value
                path = self.write_csv(directory, self.rows)
                with self.assertRaises(ValueError):
                    load_prices(path)

    def test_monthly_frames_and_restart(self):
        """Проверяет данные каждого месяца, постоянный масштаб и возврат к январю."""
        months, prices = load_prices()
        chart = PriceAnimation(months, prices)
        chart.figure.canvas.draw()
        limits = chart.ax.get_xlim(), chart.ax.get_ylim()
        for index in range(12):
            chart.draw_frame(index)
            self.assertEqual(chart.month_label.get_text(), months[index])
            self.assertEqual(chart.pointer.get_xdata(), [index + 1, index + 1])
            for line, label, series in zip(chart.lines, chart.value_labels, prices):
                self.assertEqual(list(line.get_xdata()), list(range(1, index + 2)))
                self.assertEqual(list(line.get_ydata()), series[:index + 1])
                self.assertEqual(label.get_text(), f"{series[index]:g}")
            self.assertEqual((chart.ax.get_xlim(), chart.ax.get_ylim()), limits)
        chart.reset()
        self.assertEqual(chart.month_label.get_text(), "Январь")
        self.assertEqual([len(line.get_xdata()) for line in chart.lines], [1, 1, 1, 1])
        self.assertEqual(len(chart.ax.lines), 5)
        chart.animation.event_source.stop()

    def test_standalone_export(self):
        """Запускает отдельную копию работы и читает сохраненные GIF и PNG."""
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "Копия работы с пробелами"
            (copy / "data").mkdir(parents=True)
            for name in ("main.py", "price_animation.py"):
                shutil.copy2(LAB_DIR / name, copy / name)
            shutil.copy2(DATA_FILE, copy / "data" / "prices.csv")
            source_bytes = (copy / "data" / "prices.csv").read_bytes()
            result = subprocess.run(
                [sys.executable, "-X", "utf8", "-W", "error", str(copy / "main.py")],
                cwd=directory, capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = copy / "outputs"
            self.assertEqual({path.name for path in output.iterdir()},
                             {"prices_animation.gif", "prices_final.png"})
            self.assertEqual((copy / "data" / "prices.csv").read_bytes(), source_bytes)
            with Image.open(output / "prices_animation.gif") as gif:
                self.assertEqual(gif.size, (1280, 720))
                self.assertEqual(gif.n_frames, 12)
                self.assertEqual(gif.info["loop"], 0)
                durations, frames = [], set()
                for index in range(gif.n_frames):
                    gif.seek(index)
                    durations.append(gif.info["duration"])
                    frames.add(hashlib.sha256(gif.convert("RGB").tobytes()).digest())
                self.assertEqual(durations, [800] * 11 + [2400])
                self.assertEqual(len(frames), 12)
            with Image.open(output / "prices_final.png") as png:
                self.assertEqual(png.size, (3840, 2160))
                png.verify()

    def test_custom_interval_and_output(self):
        """Проверяет другой путь сохранения и точное время коротких кадров GIF."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Мои графики"
            result = subprocess.run(
                [sys.executable, "-X", "utf8", "-W", "error", str(LAB_DIR / "main.py"),
                 "--interval", "110", "--output", str(output)],
                cwd=directory, capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with Image.open(output / "prices_animation.gif") as gif:
                durations = []
                for index in range(gif.n_frames):
                    gif.seek(index)
                    durations.append(gif.info["duration"])
                self.assertEqual(durations, [110] * 11 + [330])
            self.assertTrue((output / "prices_final.png").is_file())

    def test_invalid_interval(self):
        """Проверяет, что ошибочный параметр не запускает сохранение файлов."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "result"
            for interval in ("0", "105", "6000"):
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", str(LAB_DIR / "main.py"),
                     "--interval", interval, "--output", str(output)],
                    capture_output=True, text=True, encoding="utf-8", timeout=15,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("--interval", result.stderr)
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
