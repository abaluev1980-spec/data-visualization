"""Восемь графиков: каждая функция возвращает Figure и не открывает окно сама."""

from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon
from matplotlib.ticker import FuncFormatter

from .model import (
    Study, leader_regions, price_threshold, scenario_results, scores_at_price,
)


COLORS = {
    "snr": "#007F82", "mes2448": "#3F6FB5", "nts": "#BC542B",
    "qtech": "#8062A5", "mes2348": "#C2941C", "aquarius": "#526777",
    "mes2300": "#A96D88", "cit": "#6D8D63", "b4com": "#8B8177",
}
CRITERION_COLORS = ["#267A97", "#E3AC48", "#8063A2"]
INK = "#193341"


def russian_number(value: float, digits: int = 0) -> str:
    """Оформить число с пробелами между тысячами и десятичной запятой."""
    # Убираем двоичный след вроде 0.7837499999999999 только при отображении.
    # Обычное десятичное округление тогда дает 0,7838, как в курсовой.
    decimal = Decimal(str(round(float(value), 12)))
    rounded = decimal.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
    return f"{rounded:,.{digits}f}".replace(",", " ").replace(".", ",")


def configure_style():
    """Задает единое оформление; DejaVu Sans поставляется вместе с Matplotlib."""
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11, "text.color": INK,
        "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#CDD5D9", "axes.axisbelow": True,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "svg.fonttype": "path", "savefig.facecolor": "white", "axes.unicode_minus": False,
    })


def figure_base(number: int, title: str, subtitle: str, source: str,
                note: str = "", parameters: dict | None = None):
    """Создает полотно с заголовком, источником и пояснением к расчету."""
    fig = plt.figure(figsize=(13.5, 8.5))
    fig.text(0.045, 0.957, f"ЛАБОРАТОРНАЯ 01   /   ГРАФИК {number:02d}",
             color="#007F82", fontsize=10, weight="bold")
    fig.text(0.045, 0.908, title, fontsize=22, weight="bold")
    fig.text(0.045, 0.864, subtitle, fontsize=11, color="#526777")
    date = (parameters or {}).get("data_date", "2026-09-02")
    fig.text(0.045, 0.049, f"Источник: {source}. Данные на {date}.",
             fontsize=9, color="#526777")
    if note:
        fig.text(0.045, 0.025, note, fontsize=9, color="#526777")
    return fig


def bar_axes(fig, models, bottom: float = 0.16):
    """Размещает горизонтальные столбцы с местом для длинных названий моделей."""
    ax = fig.add_axes((0.315, bottom, 0.625, 0.64))
    positions = np.arange(len(models))
    ax.set_yticks(positions, models)
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0, pad=10)
    ax.grid(axis="x", color="#E5EAED", linewidth=0.8)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: russian_number(x, 1)))
    return ax, positions


def plot_inventory(study: Study):
    """Показывает количество и долю каждой группы действующих коммутаторов."""
    data = study.inventory
    total = int(data["count"].sum())
    fig = figure_base(1, "Состав действующего парка коммутаторов",
                      f"{total} устройство на 19 площадках; две основные группы содержат 63 устройства",
                      "data/inventory.csv", parameters=study.parameters)
    labels = [f"{row.group}\n{row.access_ports}" for row in data.itertuples()]
    ax, y = bar_axes(fig, labels, bottom=0.18)
    bars = ax.barh(y, data["count"], height=0.5,
                   color=["#007F82", "#3F6FB5", "#B4C4CC"])
    ax.set_xlim(0, data["count"].max() * 1.34)
    ax.set_xlabel("Количество устройств, шт.", labelpad=12)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: russian_number(x)))
    for bar, count in zip(bars, data["count"]):
        ax.text(count + 0.8, bar.get_y() + bar.get_height() / 2,
                f"{count}  /  {russian_number(count / total * 100, 1)} %", va="center", weight="bold")
    return fig


def plot_tco(study: Study):
    """Сравнивает затраты на покупку и электричество, упорядочив по TCO."""
    data = study.metrics.sort_values("tco_rub")
    fig = figure_base(2, "Из чего складывается стоимость владения",
                      "Покупка устройства и электроэнергия за пять лет непрерывной работы",
                      "data/switches.csv", "Оптика, лицензии, сервис, внедрение и простой в эту TCO не входят.",
                      study.parameters)
    ax, y = bar_axes(fig, data["model"])
    ax.barh(y, data["price_rub"] / 1000, height=0.58, color="#267A97", label="Покупка с НДС")
    ax.barh(y, data["energy_rub"] / 1000, left=data["price_rub"] / 1000,
            height=0.58, color="#E3AC48", label="Электроэнергия")
    for index, value in enumerate(data["tco_rub"]):
        ax.text(value / 1000 + 7, index, russian_number(value / 1000, 1), va="center", fontsize=10)
    ax.set_xlim(0, data["tco_rub"].max() / 1000 * 1.16)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: russian_number(x)))
    ax.set_xlabel("Упрощенная пятилетняя TCO, тыс. руб.", labelpad=10)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=2, frameon=False)
    return fig


def plot_criteria(study: Study):
    """Сравнивает нормированные критерии на общей цветовой шкале от 0 до 1."""
    data = study.ranking
    fig = figure_base(3, "Сравнение моделей по трем критериям",
                      "Чем темнее ячейка, тем выше оценка. Модели расположены по рейтингу SAW",
                      "data/switches.csv; data/scenarios.csv",
                      "E - экономика; F - функциональный запас; R - индекс эксплуатационной готовности.",
                      study.parameters)
    ax = fig.add_axes((0.335, 0.17, 0.49, 0.63))
    values = data[["E", "F", "R"]].to_numpy()
    mesh = ax.imshow(values, cmap="YlGnBu", vmin=0, vmax=1, aspect="auto")
    ax.set_yticks(np.arange(len(data)), data["model"])
    ax.set_xticks([0, 1, 2], ["E · экономика", "F · функциональность", "R · эксплуатация"])
    ax.xaxis.tick_top()
    ax.tick_params(length=0, pad=10)
    for (row, column), value in np.ndenumerate(values):
        ax.text(column, row, russian_number(value, 4), ha="center", va="center",
                color="white" if value >= 0.62 else INK, weight="bold", fontsize=12)
    for spine in ax.spines.values():
        spine.set_visible(False)
    cax = fig.add_axes((0.85, 0.17, 0.015, 0.63))
    fig.colorbar(mesh, cax=cax, format=FuncFormatter(lambda x, _: russian_number(x, 1)))
    return fig


def plot_ranking(study: Study):
    """Показывает итоговый рейтинг без округления при сортировке."""
    data = study.ranking
    gap = data.iloc[0]["score"] - data.iloc[1]["score"]
    weights_text = " / ".join(russian_number(w, 3) for w in study.base_weights)
    fig = figure_base(4, "Итоговый рейтинг коммутаторов",
                      f"Базовые веса E / F / R = {weights_text}; отрыв лидера - {russian_number(gap, 4)}",
                      "data/switches.csv; data/scenarios.csv",
                      "SAW - безразмерная оценка предпочтительности в принятой модели.", study.parameters)
    labels = [f"{row['rank']}.  {row['model']}" for _, row in data.iterrows()]
    ax, y = bar_axes(fig, labels)
    colors = [COLORS[model_id] if i == 0 else "#9AB4C4" for i, model_id in enumerate(data.index)]
    ax.barh(y, data["score"], height=0.58, color=colors)
    for index, value in enumerate(data["score"]):
        ax.text(value + 0.012, index, russian_number(value, 4), va="center", weight="bold")
    ax.set_xlim(0, 1.02)
    ax.set_xlabel("Итоговая оценка SAW, больше - предпочтительнее", labelpad=10)
    return fig


def plot_contributions(study: Study):
    """Разделяет каждый итоговый балл на взвешенные вклады E, F и R."""
    data = study.ranking
    fig = figure_base(5, "Вклад критериев в итоговую оценку",
                      "Каждый столбец - сумма трех взвешенных критериев; числа внутри - вклады в SAW",
                      "data/switches.csv; data/scenarios.csv", parameters=study.parameters)
    ax, y = bar_axes(fig, data["model"])
    left = np.zeros(len(data))
    for criterion, color, weight in zip(["E", "F", "R"], CRITERION_COLORS, study.base_weights):
        values = data[f"contribution_{criterion}"].to_numpy()
        ax.barh(y, values, left=left, height=0.6, color=color,
                label=f"{russian_number(weight, 3)} × {criterion}")
        for index, value in enumerate(values):
            # В очень узком фрагменте подпись наложилась бы на соседний вклад.
            if value > 0.07:
                ax.text(left[index] + value / 2, index, russian_number(value, 3),
                        ha="center", va="center", fontsize=10,
                        color=INK if criterion == "F" else "white")
        left += values
    for index, total in enumerate(left):
        ax.text(total + 0.012, index, russian_number(total, 4), va="center", fontsize=10)
    ax.set_xlim(0, 1.02)
    ax.set_xlabel("Вклад в итоговую оценку SAW", labelpad=10)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=3, frameon=False)
    return fig


def plot_scenarios(study: Study):
    """Соединяет места одной модели в разных сценариях; ось X не является временем."""
    table = scenario_results(study)
    ranks = table.pivot(index="id", columns="scenario", values="rank")[study.scenarios.index]
    fig = figure_base(6, "Места моделей при разных весах",
                      "Пять отдельных сценариев; линия соединяет места одной модели, а не наблюдения во времени",
                      "data/switches.csv; data/scenarios.csv",
                      "Рейтинг построен по неокругленным оценкам; первое место находится сверху.", study.parameters)
    ax = fig.add_axes((0.085, 0.235, 0.61, 0.565))
    x = np.arange(len(study.scenarios))
    for model_id in study.ranking.index:
        values = ranks.loc[model_id].to_numpy()
        ax.plot(x, values, color=COLORS[model_id], marker="o", markersize=7,
                linewidth=3 if model_id == "snr" else 1.8)
        ax.text(x[-1] + 0.15, values[-1], study.switches.loc[model_id, "model"],
                va="center", color=COLORS[model_id], fontsize=10, clip_on=False)
    labels = []
    for scenario_id, row in study.scenarios.iterrows():
        name = "Базовый" if scenario_id == "base" else scenario_id
        weights = "\n".join(f"{key[2:]} {russian_number(row[key], 3)}" for key in ["w_E", "w_F", "w_R"])
        labels.append(f"{name}\n{weights}")
    ax.set_xticks(x, labels, fontsize=9)
    ax.set_yticks(np.arange(1, 10))
    ax.set_ylim(9.5, 0.5)
    ax.set_xlim(-0.15, 4.1)
    ax.set_ylabel("Место в рейтинге")
    ax.grid(color="#E5EAED")
    ax.set_xlabel("Под каждым сценарием указаны веса критериев", labelpad=12)
    return fig


def plot_price_sensitivity(study: Study):
    """Строит оценки моделей при изменении цены SNR."""
    base_price = float(study.switches.loc["snr", "price_rub"])
    threshold, competitor = price_threshold(study)
    prices = np.linspace(base_price * 0.8, base_price * 1.7, 241)
    scores = np.array([scores_at_price(study, "snr", price)["score"] for price in prices])
    fig = figure_base(7, "Влияние цены SNR на итоговую оценку",
                      "Меняется только цена SNR; цены и характеристики остальных восьми моделей фиксированы",
                      "data/switches.csv; data/scenarios.csv",
                      "Порог - результат расчетного сценария; стоимость оптики, лицензий и сервиса не учтена.",
                      study.parameters)
    ax = fig.add_axes((0.085, 0.17, 0.61, 0.63))
    ax.axvspan(base_price * 0.9 / 1000, base_price * 1.1 / 1000, color="#DFEFF0", zorder=0)
    for index, model_id in enumerate(study.metrics.index):
        highlighted = model_id in ["snr", competitor]
        ax.plot(prices / 1000, scores[:, index], color=COLORS[model_id],
                linewidth=2.8 if highlighted else 1.3, alpha=1 if highlighted else 0.6,
                label=study.switches.loc[model_id, "model"])
    ax.axvline(base_price / 1000, color="#91A0A8", linestyle=":")
    ax.axvline(threshold / 1000, color="#BC542B", linestyle="--", linewidth=1)
    equality = scores_at_price(study, "snr", threshold).loc["snr", "score"]
    ax.scatter([threshold / 1000], [equality], color=INK, s=50, zorder=5)
    growth = (threshold / base_price - 1) * 100
    ax.annotate(f"Равенство с {study.switches.loc[competitor, 'model']}\n"
                f"{russian_number(threshold)} руб.  (+{russian_number(growth, 2)} %)",
                xy=(threshold / 1000, equality), xytext=(threshold / 1000 - 20, 0.94),
                ha="center", fontsize=10, arrowprops={"arrowstyle": "->", "color": INK})
    ax.set_ylim(0.56, 0.99)
    ax.set_xlim(prices[0] / 1000, prices[-1] / 1000)
    ax.set_xlabel("Цена SNR-S5311G-48TX-2AC-R, тыс. руб.", labelpad=10)
    ax.set_ylabel("Итоговая оценка SAW")
    ax.grid(color="#E5EAED")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: russian_number(x, 2)))
    ax.legend(loc="center left", bbox_to_anchor=(1.03, 0.55), frameon=False, fontsize=9)
    fig.text(0.72, 0.205, "Светлая полоса: цена SNR ±10 %.\n"
             f"Базовая цена: {russian_number(base_price)} руб.", fontsize=10, color="#526777")
    return fig


def triangle_coordinates(points):
    """Переводит веса F и R в координаты равностороннего треугольника."""
    points = np.asarray(points)
    return np.column_stack((points[:, 0] + points[:, 1] / 2, points[:, 1] * np.sqrt(3) / 2))


def plot_weight_regions(study: Study):
    """Закрашивает области лидерства и отмечает базовые веса."""
    regions = leader_regions(study)
    fig = figure_base(8, "Карта выбора при разных весах критериев",
                      "Каждая точка - сочетание неотрицательных весов E, F и R с суммой 1",
                      "data/switches.csv; data/scenarios.csv",
                      "На границах областей оценки равны; цвет обозначает лидера внутри области. Шаг сетки - 20 %.",
                      study.parameters)
    ax = fig.add_axes((0.045, 0.145, 0.64, 0.68))
    for model_id, polygon in regions.items():
        ax.add_patch(Polygon(triangle_coordinates(polygon), facecolor=COLORS[model_id],
                             edgecolor="white", linewidth=1.6, alpha=0.88))
    for weight in np.arange(0.2, 1, 0.2):
        # Три семейства линий отвечают постоянным весам E, F и R.
        for points in [[[weight, 0], [weight, 1 - weight]],
                       [[0, weight], [1 - weight, weight]],
                       [[0, 1 - weight], [1 - weight, 0]]]:
            xy = triangle_coordinates(points)
            ax.plot(xy[:, 0], xy[:, 1], color="white", alpha=0.55, linewidth=0.7, linestyle=":")
        ax.text(weight, -0.035, russian_number(weight, 1), ha="center", fontsize=9)
        ax.text(weight / 2 - 0.025, weight * np.sqrt(3) / 2, russian_number(1-weight, 1),
                ha="right", va="center", fontsize=9)
        ax.text(1 - weight / 2 + 0.025, weight * np.sqrt(3) / 2, russian_number(weight, 1),
                va="center", fontsize=9)
    outline = triangle_coordinates([[0, 0], [1, 0], [0, 1], [0, 0]])
    ax.plot(outline[:, 0], outline[:, 1], color=INK, linewidth=1)
    ax.text(0, -0.09, "E = 1\nЭкономика", ha="center", va="top", weight="bold", fontsize=11)
    ax.text(1, -0.09, "F = 1\nФункциональность", ha="center", va="top", weight="bold", fontsize=11)
    ax.text(0.5, np.sqrt(3) / 2 + 0.035, "R = 1 · Эксплуатация", ha="center", weight="bold", fontsize=11)
    point = triangle_coordinates([study.base_weights[1:]])[0]
    ax.scatter(*point, marker="*", s=230, color="white", edgecolor=INK, linewidth=1.2, zorder=5)
    ax.annotate("Базовые веса", xy=point, xytext=point + [-0.08, 0.07],
                ha="center", fontsize=10, color="white", weight="bold")
    ax.set_aspect("equal")
    ax.set_xlim(-0.13, 1.13)
    ax.set_ylim(-0.18, 0.98)
    ax.axis("off")
    legend = [Patch(facecolor=COLORS[k], label=study.switches.loc[k, "model"]) for k in regions]
    fig.legend(handles=legend, loc="upper left", bbox_to_anchor=(0.70, 0.78),
               frameon=False, title="Модели с областью лидерства", fontsize=10, labelspacing=1.2)
    weights_text = "   ".join(f"{key} = {russian_number(w, 3)}" for key, w in zip(["E", "F", "R"], study.base_weights))
    fig.text(0.72, 0.49, f"Базовые веса:\n{weights_text}\n\n"
             "Границы рассчитаны из равенств SAW.\n"
             "У остальных моделей нет области\nстрогого лидерства при этих данных.\n\n"
             "В вершине R несколько моделей\nимеют одинаковую оценку 0,9.",
             fontsize=10, color="#526777", linespacing=1.5, va="top")
    return fig


# Реестр позволяет выбрать график по номеру, не писать восемь отдельных запусков.
PLOTS = {
    1: ("inventory", "Состав действующего парка", plot_inventory),
    2: ("tco", "Структура стоимости владения", plot_tco),
    3: ("criteria", "Тепловая карта E, F, R", plot_criteria),
    4: ("ranking", "Рейтинг SAW", plot_ranking),
    5: ("contributions", "Вклад критериев в SAW", plot_contributions),
    6: ("scenarios", "Места в пяти сценариях", plot_scenarios),
    7: ("price_sensitivity", "Чувствительность к цене SNR", plot_price_sensitivity),
    8: ("weight_regions", "Карта лидеров при разных весах", plot_weight_regions),
}
