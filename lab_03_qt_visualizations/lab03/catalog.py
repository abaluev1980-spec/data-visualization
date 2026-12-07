"""Каталог графиков и подписи локальных источников данных."""

from pathlib import Path

from .data import Datasets, load_data
from .plots import PLOTS, PlotSpec, build_plot, source_path


LAB_DIR = Path(__file__).resolve().parents[1]

SOURCES = {
    "prices": f"Источник: {source_path('prices', LAB_DIR)}",
    "productivity": f"Источник: {source_path('productivity', LAB_DIR)}",
}


def get_plot(number: int) -> PlotSpec:
    """Находит описание графика по его номеру в лабораторной, а не в статье."""
    for spec in PLOTS:
        if spec.number == number:
            return spec
    raise ValueError(f"График {number} отсутствует. Допустимы номера от 1 до 15.")
