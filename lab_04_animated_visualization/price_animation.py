"""Чтение таблицы цен, построение кадров и сохранение анимации."""

import csv
from fractions import Fraction
import math
from pathlib import Path

import matplotlib as mpl
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure


DATA_FILE = Path(__file__).resolve().parent / "data" / "prices.csv"
MONTHS = (
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
)
SHORT_MONTHS = ("Янв", "Фев", "Мар", "Апр", "Май", "Июн", "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек")
PRODUCTS = ("product_1", "product_2", "product_3", "product_4")
COLORS = ("#3b6fa5", "#278879", "#8664a5", "#b9802d")
MARKERS = ("o", "s", "D", "^")


def load_prices(path: Path = DATA_FILE) -> tuple[list[str], list[list[float]]]:
    """Читает 12 месяцев и возвращает отдельный список цен для каждого товара."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["month_order", "month", *PRODUCTS]:
            raise ValueError("В CSV должны быть номер месяца, месяц и четыре столбца цен.")
        rows = list(reader)
    if len(rows) != 12:
        raise ValueError("В таблице должно быть 12 месяцев.")

    prices = [[] for _ in PRODUCTS]
    for number, row in enumerate(rows, start=1):
        if row.get("month_order") != str(number) or row.get("month") != MONTHS[number - 1]:
            raise ValueError(f"Строка {number + 1}: нарушен порядок месяцев.")
        if None in row:
            raise ValueError(f"Строка {number + 1}: лишние значения.")
        for column, product in enumerate(PRODUCTS):
            try:
                value = float(row[product])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Строка {number + 1}, {product}: цена должна быть числом.") from error
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"Строка {number + 1}, {product}: нужна конечная неотрицательная цена.")
            prices[column].append(value)
    return [row["month"] for row in rows], prices


class PriceAnimation:
    """Хранит рисунок и обновляет на нем цены текущего месяца."""

    def __init__(self, months, prices, interval=800, figure=None):
        """Создает линии, подписи и последовательность кадров."""
        self.months = months
        self.prices = prices
        self.interval = interval
        mpl.rcParams.update({"font.family": "DejaVu Sans", "axes.unicode_minus": False})
        self.figure = figure if figure is not None else Figure(figsize=(12.8, 7.2), dpi=100)
        if figure is None:
            FigureCanvasAgg(self.figure)
        self.figure.set_facecolor("white")

        self.figure.text(0.08, 0.94, "Изменение цен по месяцам", fontsize=21, weight="bold", color="#263343")
        self.figure.text(0.08, 0.895, "Четыре товара из учебной таблицы", fontsize=11, color="#56616d")
        self.ax = self.figure.add_axes((0.08, 0.18, 0.66, 0.61))
        self.ax.set_facecolor("white")
        self.ax.set_xlim(0.6, 12.4)
        # Границы считаются один раз по всему году и не прыгают между кадрами.
        upper = max(5, math.ceil(max(max(series) for series in prices) / 5) * 5)
        self.ax.set_ylim(0, upper)
        self.ax.set_yticks(range(0, upper + 1, 5))
        self.ax.set_xticks(range(1, 13), SHORT_MONTHS)
        self.ax.set_xlabel("Месяц", labelpad=10, fontsize=11)
        self.ax.set_ylabel("Цена, ед. исходной таблицы", labelpad=10, fontsize=11)
        self.ax.tick_params(axis="both", length=0, pad=8, labelsize=10, colors="#414c58")
        self.ax.grid(axis="y", color="#dfe4e9", linewidth=0.8)
        self.ax.set_axisbelow(True)
        for side in ("top", "right"):
            self.ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            self.ax.spines[side].set_color("#c5ccd3")

        self.pointer = self.ax.axvline(1, color="#a4abb3", linestyle="--", linewidth=1, zorder=1)
        self.lines = []
        self.value_labels = []
        self.figure.text(0.80, 0.84, "Текущий месяц", fontsize=10, color="#56616d")
        self.month_label = self.figure.text(0.80, 0.79, "", fontsize=17, weight="bold", color="#263343")
        for index, (color, marker) in enumerate(zip(COLORS, MARKERS)):
            line, = self.ax.plot([], [], color=color, marker=marker, markersize=5,
                                 linewidth=2.2, label=f"Товар {index + 1}", zorder=3)
            self.lines.append(line)
            y = 0.68 - index * 0.14
            self.figure.text(0.80, y, f"Товар {index + 1}", color=color, fontsize=11, weight="bold")
            label = self.figure.text(0.80, y - 0.055, "", color="#263343", fontsize=23)
            self.value_labels.append(label)
        self.figure.legend(handles=self.lines, loc="upper left", bbox_to_anchor=(0.072, 0.87),
                           ncol=4, frameon=False, fontsize=10, handlelength=2.5)
        self.progress = self.figure.text(0.74, 0.095, "", ha="right", fontsize=10, color="#56616d")
        self.figure.text(0.08, 0.04,
                         "Источник: data/prices.csv. Год и валюта не указаны.",
                         fontsize=9, color="#56616d")

        # Два повтора декабря дают паузу в конце, в том числе в сохраненном GIF.
        self.frame_order = list(range(len(months))) + [len(months) - 1] * 2
        self.draw_frame(0)
        self.animation = FuncAnimation(
            self.figure, self.draw_frame, frames=self.frame_order, init_func=self.reset,
            interval=interval, repeat=True, blit=False,
        )

    def reset(self):
        """Возвращает график к январю перед новым кругом анимации."""
        return self.draw_frame(0)

    def draw_frame(self, index):
        """Показывает цены до выбранного месяца, не добавляя промежуточных значений."""
        x = list(range(1, index + 2))
        for line, label, series in zip(self.lines, self.value_labels, self.prices):
            line.set_data(x, series[:index + 1])
            label.set_text(f"{series[index]:g}")
        self.pointer.set_xdata([index + 1, index + 1])
        self.month_label.set_text(self.months[index])
        self.progress.set_text(f"Месяц {index + 1} из {len(self.months)}")
        return [*self.lines, *self.value_labels, self.pointer, self.month_label, self.progress]

    def save(self, output: Path) -> tuple[Path, Path]:
        """Записывает GIF и полный график за январь-декабрь в PNG."""
        output.mkdir(parents=True, exist_ok=True)
        gif_path = output / "prices_animation.gif"
        png_path = output / "prices_final.png"
        # Обычное деление может округлить 110 мс до 109 мс. Дробь сохраняет точное время.
        writer = PillowWriter(fps=Fraction(1000, self.interval))
        self.animation.save(gif_path, writer=writer, dpi=100)
        self.draw_frame(len(self.months) - 1)
        self.figure.savefig(png_path, dpi=300, facecolor="white")
        return gif_path, png_path
