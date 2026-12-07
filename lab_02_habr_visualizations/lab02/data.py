"""Чтение двух учебных таблиц и общие расчеты для визуализаций."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import linregress


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PRODUCTS = ("product_1", "product_2", "product_3", "product_4")
PRODUCT_NAMES = ("Товар 1", "Товар 2", "Товар 3", "Товар 4")
INDICATORS = ("y1", "y2", "x6", "x17", "x19")
MONTHS = (
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
)
MONTH_SHORT = ("янв", "фев", "мар", "апр", "май", "июн",
               "июл", "авг", "сен", "окт", "ноя", "дек")


@dataclass(frozen=True)
class Datasets:
    """Две таблицы, которые можно один раз загрузить и передать всем графикам."""

    prices: pd.DataFrame
    productivity: pd.DataFrame


def load_data(data_dir: Path = DATA_DIR) -> Datasets:
    """Читает CSV и проверяет, нет ли пропусков и неверных чисел."""
    prices = pd.read_csv(data_dir / "prices.csv", encoding="utf-8")
    productivity = pd.read_csv(data_dir / "productivity.csv", encoding="utf-8")
    required_prices = {"month_order", "month", *PRODUCTS}
    required_productivity = {"record_id", "source_row", "source_number", *INDICATORS}
    if not required_prices.issubset(prices.columns):
        raise ValueError("В prices.csv отсутствуют обязательные столбцы.")
    if not required_productivity.issubset(productivity.columns):
        raise ValueError("В productivity.csv отсутствуют обязательные столбцы.")
    prices = prices.sort_values("month_order").reset_index(drop=True)
    productivity = productivity.sort_values("source_row").reset_index(drop=True)
    if prices["month_order"].tolist() != list(range(1, 13)) or prices["month"].tolist() != list(MONTHS):
        raise ValueError("Таблица цен должна содержать все 12 месяцев по одному разу.")
    if len(productivity) != 17 or productivity["record_id"].duplicated().any():
        raise ValueError("Ожидаются 17 записей с уникальными record_id.")
    if productivity["source_row"].tolist() != list(range(2, 19)):
        raise ValueError("Нарушена связь записей со строками исходного Excel.")
    if prices.isna().any().any() or productivity.isna().any().any():
        raise ValueError("В исходных данных обнаружены пропуски.")
    for frame, columns in ((prices, PRODUCTS), (productivity, INDICATORS)):
        values = frame[list(columns)].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values <= 0).any():
            raise ValueError("Числовые показатели должны быть конечными и положительными.")
    # Исходный номер не является ключом: две разные строки имеют номер 3.
    return Datasets(prices=prices, productivity=productivity)


def price_pairs(prices: pd.DataFrame) -> pd.DataFrame:
    """Считает месяцы с одинаковой парой цен товаров 1 и 2."""
    return prices.groupby(["product_1", "product_2"], sort=True).size().reset_index(name="count")


def standardize(values: pd.Series) -> pd.Series:
    """Выражает отклонение от среднего в выборочных стандартных отклонениях."""
    deviation = values.std(ddof=1)
    if not np.isfinite(deviation) or deviation == 0:
        raise ValueError("Для стандартизации нужны разные числовые значения.")
    return (values - values.mean()) / deviation


def fit_productivity(productivity: pd.DataFrame):
    """Находит прямую y2 = a + b·x17 методом наименьших квадратов."""
    return linregress(productivity["x17"], productivity["y2"])


def endpoint_prices(prices: pd.DataFrame) -> pd.DataFrame:
    """Сравнивает январь и декабрь для каждого из четырех товаров."""
    by_month = prices.set_index("month_order")
    return pd.DataFrame({
        "product": PRODUCT_NAMES,
        "january": by_month.loc[1, list(PRODUCTS)].to_numpy(dtype=float),
        "december": by_month.loc[12, list(PRODUCTS)].to_numpy(dtype=float),
    })


def season_for_month(month: int) -> str:
    """Определяет календарный сезон; это подпись месяца, а не новая величина."""
    if month in (12, 1, 2):
        return "Зима"
    if month in (3, 4, 5):
        return "Весна"
    if month in (6, 7, 8):
        return "Лето"
    return "Осень"


def record_labels(productivity: pd.DataFrame) -> list[str]:
    """Показывает уникальный код записи рядом с исходным, иногда повторным номером."""
    return [f"{row.record_id}  ·  №{row.source_number}" for row in productivity.itertuples()]
