"""Загрузка данных и расчеты по второй главе курсовой."""

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd


CRITERIA = ["E", "F", "R"]
DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@dataclass
class Study:
    """Исходные таблицы, параметры исследования и рассчитанные критерии."""

    inventory: pd.DataFrame
    switches: pd.DataFrame
    scenarios: pd.DataFrame
    parameters: dict
    metrics: pd.DataFrame

    @property
    def base_weights(self) -> np.ndarray:
        """Возвращает три веса базового сценария в порядке E, F, R."""
        return self.scenarios.loc["base", ["w_E", "w_F", "w_R"]].to_numpy(float)

    @property
    def ranking(self) -> pd.DataFrame:
        """Возвращает рейтинг без округления оценок."""
        return score_metrics(self.metrics, self.base_weights).sort_values(
            "score", ascending=False, kind="stable"
        )


def checked_weights(values, size: int = 3) -> np.ndarray:
    """Проверяет, что веса неотрицательны и их сумма равна 1."""
    weights = np.asarray(values, dtype=float)
    if (weights.shape != (size,) or not np.isfinite(weights).all()
            or (weights < 0).any() or not np.isclose(weights.sum(), 1, atol=1e-10, rtol=0)):
        raise ValueError(f"Нужны {size} неотрицательных весов с суммой 1.")
    return weights


def normalize_cost(costs) -> np.ndarray:
    """Переводит затраты в E: меньшая стоимость получает большую оценку.

    При равных затратах все модели получают 1. Это не меняет их взаимный
    порядок и позволяет избежать деления на ноль.
    """
    costs = np.asarray(costs, dtype=float)
    if costs.ndim != 1 or not len(costs) or not np.isfinite(costs).all():
        raise ValueError("Затраты должны быть непустым массивом конечных чисел.")
    spread = costs.max() - costs.min()
    if spread == 0:
        return np.ones_like(costs)
    return (costs.max() - costs) / spread


def compute_metrics(switches: pd.DataFrame, parameters: dict) -> pd.DataFrame:
    """Считает TCO и критерии E, F, R из исходных характеристик.

    Расходы на электричество округляются до копеек, как в таблице 2.5.
    Критерии и итоговые оценки до отображения не округляются.
    """
    result = switches.copy()
    p = parameters
    daily_cost = (p["day_hours"] * p["day_tariff_rub_kwh"]
                  + p["night_hours"] * p["night_tariff_rub_kwh"])
    result["energy_rub"] = (
        result["power_w"] / 1000 * p["days_per_year"] * p["years"] * daily_cost
    ).round(2)
    result["tco_rub"] = result["price_rub"] + result["energy_rub"]
    result["E"] = normalize_cost(result["tco_rub"])

    # После заданного порога рост характеристики уже не увеличивает оценку.
    result["U"] = (
        0.5 * (result["uplink_max_gbps"] / p["uplink_speed_cap_gbps"]).clip(upper=1)
        + 0.5 * (result["uplink_total_gbps"] / p["uplink_total_cap_gbps"]).clip(upper=1)
    )
    result["M"] = (result["mac_addresses"] / p["mac_cap"]).clip(upper=1)
    result["D"] = (result["warranty_years"] / p["warranty_cap_years"]).clip(upper=1)
    result["F"] = result[["U", "M", "l3_score"]].to_numpy() @ checked_weights(
        p["functional_weights"]
    )
    result["R"] = result[
        ["power_score", "software_score", "support_score", "D"]
    ].to_numpy() @ checked_weights(p["readiness_weights"], size=4)
    return result


def score_metrics(metrics: pd.DataFrame, weights) -> pd.DataFrame:
    """Считает SAW, вклады критериев и места; равенства получают общее место."""
    weights = checked_weights(weights)
    result = metrics.copy()
    for criterion, weight in zip(CRITERIA, weights):
        result[f"contribution_{criterion}"] = result[criterion] * weight
    result["score"] = result[CRITERIA].to_numpy() @ weights
    result["rank"] = result["score"].rank(ascending=False, method="min").astype(int)
    return result


def load_study(data_dir: Path = DATA_DIR) -> Study:
    """Читает таблицы и проверяет числа перед расчетом."""
    inventory = pd.read_csv(data_dir / "inventory.csv")
    switches = pd.read_csv(data_dir / "switches.csv").set_index("id")
    scenarios = pd.read_csv(data_dir / "scenarios.csv").set_index("id")
    if not switches.index.is_unique or not scenarios.index.is_unique:
        raise ValueError("Идентификаторы моделей и сценариев не должны повторяться.")
    parameters = json.loads((data_dir / "parameters.json").read_text(encoding="utf-8"))
    numeric = switches.drop(columns="model").to_numpy(float)
    if switches.empty or not np.isfinite(numeric).all() or (numeric < 0).any():
        raise ValueError("Характеристики должны быть конечными неотрицательными числами.")
    if (switches["price_rub"] <= 0).any():
        raise ValueError("Цена каждого устройства должна быть положительной.")
    for column in ["l3_score", "power_score", "software_score", "support_score"]:
        if (switches[column] > 1).any():
            raise ValueError(f"Подоценка {column} должна лежать между 0 и 1.")
    counts = inventory["count"].to_numpy(float)
    if not len(counts) or not np.isfinite(counts).all() or (counts <= 0).any() or (counts % 1).any():
        raise ValueError("Количество устройств должно быть положительным целым числом.")
    for key in ["years", "days_per_year", "uplink_speed_cap_gbps", "uplink_total_cap_gbps",
                "mac_cap", "warranty_cap_years"]:
        if not np.isfinite(parameters[key]) or parameters[key] <= 0:
            raise ValueError(f"Параметр {key} должен быть положительным.")
    for key in ["day_hours", "night_hours", "day_tariff_rub_kwh", "night_tariff_rub_kwh"]:
        if not np.isfinite(parameters[key]) or parameters[key] < 0:
            raise ValueError(f"Параметр {key} должен быть неотрицательным.")
    if parameters["day_hours"] + parameters["night_hours"] != 24:
        raise ValueError("Дневной и ночной периоды должны составлять 24 часа.")
    if "base" not in scenarios.index:
        raise ValueError("В scenarios.csv отсутствует базовый сценарий base.")
    for _, row in scenarios.iterrows():
        checked_weights(row[["w_E", "w_F", "w_R"]])
    return Study(inventory, switches, scenarios, parameters, compute_metrics(switches, parameters))


def scenario_results(study: Study) -> pd.DataFrame:
    """Собирает результаты всех пяти сценариев в одну таблицу для экспорта."""
    tables = []
    for scenario_id, scenario in study.scenarios.iterrows():
        weights = scenario[["w_E", "w_F", "w_R"]].to_numpy(float)
        table = score_metrics(study.metrics, weights)[["model", "score", "rank"]].reset_index()
        table.insert(0, "scenario", scenario_id)
        for column, weight in zip(["w_E", "w_F", "w_R"], weights):
            table[column] = weight
        tables.append(table)
    return pd.concat(tables, ignore_index=True)


def scores_at_price(study: Study, model_id: str, price: float) -> pd.DataFrame:
    """Меняет одну цену и пересчитывает TCO и оценки всех моделей."""
    if model_id not in study.switches.index or not np.isfinite(price) or price <= 0:
        raise ValueError("Укажите существующую модель и положительную конечную цену.")
    changed = study.switches.copy()
    changed["price_rub"] = changed["price_rub"].astype(float)
    changed.loc[model_id, "price_rub"] = price
    return score_metrics(compute_metrics(changed, study.parameters), study.base_weights)


def price_threshold(study: Study, model_id: str = "snr") -> tuple[float, str]:
    """Находит цену потери единоличного лидерства методом деления отрезка пополам.

    На каждой итерации сравниваем выбранную модель со всеми конкурентами,
    поэтому пересечение не привязано заранее к определенному второму месту.
    """
    def margin(price):
        scores = scores_at_price(study, model_id, price)["score"]
        return scores.loc[model_id] - scores.drop(model_id).max()

    left = float(study.switches.loc[model_id, "price_rub"])
    if margin(left) <= 0:
        raise ValueError("В базовом сценарии выбранная модель должна быть единственным лидером.")
    right = left * 2
    for _ in range(40):
        if margin(right) <= 0:
            break
        right *= 2
    else:
        raise ValueError("Не найден порог цены: модель остается лидером.")
    for _ in range(60):
        middle = (left + right) / 2
        if margin(middle) > 0:
            left = middle
        else:
            right = middle
    price = (left + right) / 2
    competitor = scores_at_price(study, model_id, price)["score"].drop(model_id).idxmax()
    return price, competitor


def clip_polygon(polygon: np.ndarray, a: float, b: float, c: float) -> np.ndarray:
    """Оставляет часть многоугольника, где a*x + b*y + c >= 0.

    Внутри треугольника x - вес F, y - вес R, а вес E равен 1-x-y.
    Пересечение границы с ребром находится по линейной интерполяции.
    """
    kept = []
    for start, end in zip(polygon, np.roll(polygon, -1, axis=0)):
        f_start = a * start[0] + b * start[1] + c
        f_end = a * end[0] + b * end[1] + c
        start_inside, end_inside = f_start >= -1e-12, f_end >= -1e-12
        if start_inside != end_inside:
            kept.append(start + f_start / (f_start - f_end) * (end - start))
        if end_inside:
            kept.append(end)
    return np.asarray(kept, dtype=float).reshape(-1, 2)


def polygon_area(polygon: np.ndarray) -> float:
    """Считает площадь многоугольника для отсечения вырожденных областей."""
    if len(polygon) < 3:
        return 0.0
    x, y = polygon.T
    return float(abs(x @ np.roll(y, 1) - y @ np.roll(x, 1)) / 2)


def leader_regions(study: Study) -> dict[str, np.ndarray]:
    """Находит области весов, в которых каждая модель занимает первое место.

    Это расчет границ, а не случайная выборка весов. На общих границах
    оценки равны. Области нулевой площади не объявляются уникальным лидерством.
    """
    criteria = study.metrics[CRITERIA]
    regions = {}
    for model_id, values in criteria.iterrows():
        polygon = np.array([[0., 0.], [1., 0.], [0., 1.]])
        for competitor, other in criteria.iterrows():
            if competitor == model_id:
                continue
            delta = values.to_numpy() - other.to_numpy()
            polygon = clip_polygon(polygon, delta[1] - delta[0], delta[2] - delta[0], delta[0])
            if not len(polygon):
                break
        if polygon_area(polygon) > 1e-10:
            regions[model_id] = polygon
    return regions
