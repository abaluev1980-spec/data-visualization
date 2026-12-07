"""15 графиков по двум таблицам. Эти же функции используются в работе №3."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Callable

import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
from matplotlib.ticker import MaxNLocator
import numpy as np
from scipy.spatial import ConvexHull
from scipy.stats import gaussian_kde

from .data import (
    DATA_DIR, Datasets, INDICATORS, MONTH_SHORT, PRODUCTS, PRODUCT_NAMES,
    endpoint_prices, fit_productivity, load_data, price_pairs,
    record_labels, season_for_month, standardize,
)


TEAL, BLUE, AMBER, PURPLE = "#147D92", "#466CC8", "#D28B26", "#8859A9"
COLORS = (TEAL, BLUE, AMBER, PURPLE)
INK, MUTED, GRID = "#203247", "#596A7C", "#E5EAF0"
PRICE_UNIT = "Цена, ед. исходной таблицы"
X_LABEL = "Фондовооруженность на одного рабочего, тыс. руб. (x17)"
Y_LABEL = "Выработка на одного рабочего, тыс. руб. (y2)"
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 11,
    "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": "#CAD3DD", "axes.spines.top": False,
    "axes.spines.right": False, "axes.titleweight": "bold",
    "axes.labelpad": 12, "legend.frameon": False,
    "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "svg.fonttype": "path", "axes.unicode_minus": False,
}


def _grid(ax, axis: str = "both") -> None:
    """Добавляет легкую сетку под данными, чтобы легче сравнивать значения."""
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, linewidth=0.8)


def _price_axis(ax) -> None:
    """Подписывает одинаковые оси для диаграмм пар цен."""
    ax.set(xlabel="Цена товара 1, ед. исходной таблицы",
           ylabel="Цена товара 2, ед. исходной таблицы", xlim=(8.8, 18.2), ylim=(16.7, 26.6))
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    _grid(ax)


def scatter(fig: Figure, data: Datasets) -> None:
    """Строит точки по двум показателям, а текучесть кадров показывает цветом."""
    table = data.productivity
    ax = fig.add_subplot()
    dots = ax.scatter(table["x17"], table["y2"], c=table["x6"], cmap="viridis",
                      s=105, edgecolor="white", linewidth=0.8)
    fig.colorbar(dots, ax=ax, pad=0.03, fraction=0.045, label="Текучесть кадров, % (x6)")
    ax.set(xlabel=X_LABEL, ylabel=Y_LABEL)
    ax.margins(0.09)
    _grid(ax)


def bubble(fig: Figure, data: Datasets) -> None:
    """Сравнивает пары цен; площадь круга передает цену четвертого товара."""
    table = data.prices.copy()
    table["season"] = table["month_order"].map(season_for_month)
    ax = fig.add_subplot()
    fig.subplots_adjust(right=0.73)
    seasons = {"Зима": BLUE, "Весна": TEAL, "Лето": AMBER, "Осень": PURPLE}
    # Три летние точки образуют треугольник; в других сезонах точки лежат на прямой.
    # Эта обводка выделяет группу наблюдений и не является областью прогноза.
    summer = table.loc[table["season"] == "Лето", ["product_1", "product_2"]].to_numpy()
    hull = ConvexHull(summer)
    ax.add_patch(Polygon(summer[hull.vertices], facecolor=AMBER, edgecolor=AMBER,
                         alpha=0.14, linewidth=2.5, zorder=1))
    for season, color in seasons.items():
        group = table[table["season"] == season]
        ax.scatter(group["product_1"], group["product_2"], s=group["product_4"] * 16,
                   color=color, alpha=0.6, edgecolor="white", linewidth=1.2,
                   label=season, zorder=2)
    # У совпадающих пар одна общая подпись: координаты не сдвигаются.
    for (x, y), group in table.groupby(["product_1", "product_2"]):
        label = ", ".join(MONTH_SHORT[i - 1] for i in group["month_order"])
        ax.annotate(label, (x, y), xytext=(8, 9), textcoords="offset points", fontsize=9)
    legend = ax.legend(title="Цвет - сезон", loc="upper left", bbox_to_anchor=(1.03, 1.02))
    ax.add_artist(legend)
    sizes = [22, 24, 26]
    handles = [ax.scatter([], [], s=value * 16, color=MUTED, alpha=0.55) for value in sizes]
    ax.legend(handles, [str(value) for value in sizes], title="Площадь круга -\nцена товара 4",
              loc="upper left", bbox_to_anchor=(1.03, 0.58), labelspacing=1.5)
    _price_axis(ax)


def regression(fig: Figure, data: Datasets) -> None:
    """Добавляет к исходным точкам одну оцененную прямую без причинных выводов."""
    table = data.productivity
    fit = fit_productivity(table)
    ax = fig.add_subplot()
    x_line = np.linspace(table["x17"].min(), table["x17"].max(), 200)
    ax.scatter(table["x17"], table["y2"], color=TEAL, s=90, edgecolor="white", label="17 записей")
    ax.plot(x_line, fit.intercept + fit.slope * x_line, color=AMBER, linewidth=2.5, label="Линейная регрессия")
    sign = "+" if fit.slope >= 0 else "-"
    ax.text(0.98, 0.96, f"y2 = {fit.intercept:.2f} {sign} {abs(fit.slope):.3f} · x17\n"
            f"r = {fit.rvalue:.3f};  R² = {fit.rvalue ** 2:.6f}",
            transform=ax.transAxes, ha="right", va="top", fontsize=12,
            bbox={"boxstyle": "round,pad=0.7", "facecolor": "#F3F6F9", "edgecolor": "none"})
    ax.set(xlabel=X_LABEL, ylabel=Y_LABEL)
    ax.margins(x=0.08, y=0.16)
    ax.legend(loc="lower left")
    _grid(ax)


def strip(fig: Figure, data: Datasets) -> None:
    """Разделяет цены по товарам, слегка раздвигая точки только по горизонтали."""
    ax = fig.add_subplot()
    rng = np.random.default_rng(42)
    for position, (column, color) in enumerate(zip(PRODUCTS, COLORS), 1):
        offsets = rng.uniform(-0.15, 0.15, len(data.prices))
        ax.scatter(position + offsets, data.prices[column], color=color, s=65,
                   alpha=0.8, edgecolor="white", linewidth=0.6)
    ax.set(xticks=range(1, 5), xticklabels=PRODUCT_NAMES, xlim=(0.5, 4.5), ylabel=PRICE_UNIT)
    _grid(ax, "y")


def counts(fig: Figure, data: Datasets) -> None:
    """Заменяет совпавшие пары одной точкой с площадью, пропорциональной числу месяцев."""
    pairs = price_pairs(data.prices)
    ax = fig.add_subplot()
    ax.scatter(pairs["product_1"], pairs["product_2"], s=pairs["count"] * 330,
               color=TEAL, alpha=0.85, edgecolor="white", linewidth=1.5)
    for row in pairs.itertuples():
        ax.text(row.product_1, row.product_2, str(row.count), ha="center", va="center",
                color="white", weight="bold", fontsize=11)
    handles = [ax.scatter([], [], s=count * 330, color=TEAL, alpha=0.85)
               for count in sorted(pairs["count"].unique())]
    ax.legend(handles, [f"{count} мес." for count in sorted(pairs["count"].unique())],
              title="Число совпадений", loc="lower right", labelspacing=1.8, borderpad=1)
    _price_axis(ax)


def marginal_histograms(fig: Figure, data: Datasets) -> None:
    """Добавляет к диаграмме рассеяния распределение каждого из двух показателей."""
    table = data.productivity
    grid = fig.add_gridspec(4, 4, hspace=0.08, wspace=0.08)
    main = fig.add_subplot(grid[1:, :3])
    top = fig.add_subplot(grid[0, :3], sharex=main)
    right = fig.add_subplot(grid[1:, 3], sharey=main)
    main.scatter(table["x17"], table["y2"], color=TEAL, s=75, edgecolor="white")
    top.hist(table["x17"], bins=5, color=BLUE, edgecolor="white")
    right.hist(table["y2"], bins=5, orientation="horizontal", color=AMBER, edgecolor="white")
    main.set(xlabel=X_LABEL, ylabel=Y_LABEL)
    top.set_ylabel("Записей", fontsize=10)
    right.set_xlabel("Записей", fontsize=10)
    top.tick_params(labelbottom=False)
    right.tick_params(labelleft=False)
    top.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=3))
    right.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=3))
    _grid(main)


def correlation(fig: Figure, data: Datasets) -> None:
    """Считает корреляции Пирсона только между пятью числовыми показателями."""
    matrix = data.productivity[list(INDICATORS)].corr(method="pearson")
    fig.subplots_adjust(left=0.12, right=0.82, bottom=0.19)
    ax = fig.add_subplot()
    cmap = mpl.colors.LinearSegmentedColormap.from_list("balanced", [BLUE, "#F8F9FB", "#B94E51"])
    heatmap = ax.imshow(matrix, vmin=-1, vmax=1, cmap=cmap)
    for row in range(len(matrix)):
        for column in range(len(matrix)):
            value = matrix.iloc[row, column]
            ax.text(column, row, f"{value:.3f}", ha="center", va="center",
                    color="white" if abs(value) > 0.65 else INK, fontsize=12)
    ax.set(xticks=range(5), yticks=range(5), xticklabels=INDICATORS, yticklabels=INDICATORS)
    fig.colorbar(heatmap, ax=ax, label="Коэффициент корреляции r", shrink=0.92, pad=0.06)
    fig.text(0.74, 0.13, "y1, y2 - выработка; x6 - текучесть;\nx17 - фондовооруженность; x19 - электровооруженность",
             ha="right", fontsize=9, color=MUTED)


def pairwise(fig: Figure, data: Datasets) -> None:
    """Показывает все пары четырех показателей; на диагонали - их гистограммы."""
    columns = ("y1", "y2", "x17", "x19")
    labels = ("y1, тыс. руб.", "y2, тыс. руб.", "x17, тыс. руб.", "x19, кВт")
    fig.subplots_adjust(left=0.09, right=0.95, bottom=0.14, top=0.84, wspace=0.28, hspace=0.26)
    axes = fig.subplots(4, 4)
    for row, y_column in enumerate(columns):
        for column, x_column in enumerate(columns):
            ax = axes[row, column]
            if row == column:
                ax.hist(data.productivity[x_column], bins=5, color=COLORS[row], edgecolor="white")
                ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=3))
                ax.text(0.95, 0.93, "частота", transform=ax.transAxes, ha="right", va="top", fontsize=8)
            else:
                ax.scatter(data.productivity[x_column], data.productivity[y_column],
                           s=25, color=TEAL, alpha=0.8, edgecolor="white", linewidth=0.4)
                ax.yaxis.set_major_locator(MaxNLocator(nbins=3))
            ax.xaxis.set_major_locator(MaxNLocator(nbins=3))
            ax.tick_params(labelsize=8, pad=3)
            if row == 3:
                ax.set_xlabel(labels[column], fontsize=10)
            if column == 0:
                ax.set_ylabel(labels[row] if row != column else "Записей (y1)", fontsize=10)
            _grid(ax)


def diverging(fig: Figure, data: Datasets) -> None:
    """Сравнивает выработку со средним уровнем после стандартизации по выборке."""
    table = data.productivity.assign(z=standardize(data.productivity["y2"]))
    table = table.sort_values("z")
    ax = fig.add_subplot()
    fig.subplots_adjust(left=0.16)
    positions = np.arange(len(table))
    ax.barh(positions, table["z"], color=[TEAL if value >= 0 else AMBER for value in table["z"]], height=0.7)
    for position, value in zip(positions, table["z"]):
        ax.text(value + (0.04 if value >= 0 else -0.04), position, f"{value:+.2f}",
                va="center", ha="left" if value >= 0 else "right", fontsize=9)
    ax.axvline(0, color=INK, linewidth=1)
    ax.set(yticks=positions, yticklabels=record_labels(table),
           xlabel="Отклонение выработки y2 от среднего, стандартных отклонений (z)")
    ax.tick_params(axis="y", labelsize=9)
    ax.margins(x=0.18, y=0.025)
    _grid(ax, "x")


def ordered_bars(fig: Figure, data: Datasets) -> None:
    """Сортирует все записи по выработке, сохранив связь с исходным номером."""
    table = data.productivity.sort_values("y2", ascending=False)
    ax = fig.add_subplot()
    fig.subplots_adjust(left=0.16)
    positions = np.arange(len(table))
    bars = ax.barh(positions, table["y2"], color=TEAL, height=0.7)
    ax.bar_label(bars, labels=[f"{value:.2f}" for value in table["y2"]], padding=5, fontsize=9)
    ax.set(yticks=positions, yticklabels=record_labels(table), xlabel=Y_LABEL,
           xlim=(0, table["y2"].max() * 1.14))
    ax.invert_yaxis()
    ax.tick_params(axis="y", labelsize=9)
    ax.margins(y=0.025)
    _grid(ax, "x")


def dumbbell(fig: Figure, data: Datasets) -> None:
    """Соединяет январскую и декабрьскую цены одного и того же товара."""
    table = endpoint_prices(data.prices)
    ax = fig.add_subplot()
    positions = np.arange(len(table))
    ax.hlines(positions, table["january"], table["december"], color="#B8C5D1", linewidth=4)
    ax.scatter(table["january"], positions, s=125, color=BLUE, label="Январь", zorder=3)
    ax.scatter(table["december"], positions, s=125, color=AMBER, label="Декабрь", zorder=3)
    for position, row in enumerate(table.itertuples()):
        ax.annotate(f"{row.january:g}", (row.january, position), xytext=(0, 15),
                    textcoords="offset points", ha="center", color=BLUE)
        ax.annotate(f"{row.december:g}", (row.december, position), xytext=(0, -23),
                    textcoords="offset points", ha="center", color="#996518")
    ax.set(yticks=positions, yticklabels=table["product"], xlabel=PRICE_UNIT,
           ylim=(-0.7, 3.9), xlim=(8, 27))
    ax.invert_yaxis()
    ax.legend(loc="lower left", ncols=2)
    _grid(ax, "x")


def histogram(fig: Figure, data: Datasets) -> None:
    """Считает частоты цен каждого товара в одинаковых интервалах шириной 3."""
    ax = fig.add_subplot()
    # Общие границы охватывают все цены. Последний интервал включает правый край.
    bins = np.arange(6, 28, 3)
    ax.hist([data.prices[column] for column in PRODUCTS], bins=bins,
            color=COLORS, label=PRODUCT_NAMES, edgecolor="white", rwidth=0.9)
    ax.set(xlabel=PRICE_UNIT, ylabel="Число месяцев в интервале", xticks=bins)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(ncols=4, loc="upper left")
    ax.margins(y=0.25)
    _grid(ax, "y")


def density(fig: Figure, data: Datasets) -> None:
    """Строит плотность цен и отмечает исходные наблюдения засечками."""
    ax = fig.add_subplot()
    grid = np.linspace(3, 30, 500)
    for column, name, color in zip(PRODUCTS, PRODUCT_NAMES, COLORS):
        kde = gaussian_kde(data.prices[column], bw_method="scott")
        values = kde(grid)
        ax.plot(grid, values, color=color, linewidth=2.3, label=name)
        ax.fill_between(grid, values, color=color, alpha=0.08)
        ax.plot(data.prices[column], np.zeros(len(data.prices)), "|", color=color,
                markersize=11, markeredgewidth=1.3, clip_on=False)
    ax.set(xlabel=PRICE_UNIT, ylabel="Оценка плотности, 1 / ед. цены", xlim=(3, 30), ylim=(0, None))
    ax.legend(loc="upper left", ncols=2)
    _grid(ax)


def boxplot(fig: Figure, data: Datasets) -> None:
    """Сравнивает медианы, квартильные интервалы и выбросы четырех товаров."""
    ax = fig.add_subplot()
    boxes = ax.boxplot([data.prices[column] for column in PRODUCTS], tick_labels=PRODUCT_NAMES,
                       widths=0.55, patch_artist=True, whis=1.5,
                       medianprops={"color": INK, "linewidth": 2},
                       flierprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": MUTED})
    for patch, color in zip(boxes["boxes"], COLORS):
        patch.set(facecolor=color, alpha=0.45, edgecolor=color)
    ax.set_ylabel(PRICE_UNIT)
    _grid(ax, "y")


def violin(fig: Figure, data: Datasets) -> None:
    """Показывает форму распределения вместе с медианой и всеми 12 ценами."""
    ax = fig.add_subplot()
    values = [data.prices[column].to_numpy() for column in PRODUCTS]
    violins = ax.violinplot(values, positions=range(1, 5), widths=0.75,
                           showmedians=True, showextrema=False, bw_method="scott", points=200)
    for body, color in zip(violins["bodies"], COLORS):
        body.set(facecolor=color, edgecolor=color, alpha=0.3)
    violins["cmedians"].set(color=INK, linewidth=2)
    rng = np.random.default_rng(42)
    for position, (prices, color) in enumerate(zip(values, COLORS), 1):
        ax.scatter(position + rng.uniform(-0.06, 0.06, len(prices)), prices,
                   s=25, color=color, edgecolor="white", linewidth=0.5, zorder=3)
    ax.set(xticks=range(1, 5), xticklabels=PRODUCT_NAMES, ylabel=PRICE_UNIT, xlim=(0.5, 4.5))
    ax.legend(handles=[Line2D([], [], color=INK, linewidth=2, label="Медиана"),
                       Line2D([], [], color=TEAL, marker="o", linestyle="none", label="Исходная цена")],
              loc="upper left", ncols=2)
    ax.margins(y=0.18)
    _grid(ax, "y")


@dataclass(frozen=True)
class PlotSpec:
    """Описание графика для командной строки и будущего списка в интерфейсе Qt."""

    number: int
    article_number: int
    slug: str
    title: str
    description: str
    dataset: str
    note: str
    draw: Callable[[Figure, Datasets], None]
    figsize: tuple[float, float] = (13.5, 8.5)


PLOTS = (
    PlotSpec(1, 1, "scatter", "Диаграмма рассеяния",
             "Фондовооруженность и выработка; цвет показывает текучесть кадров.", "productivity",
             "Каждая точка - одна исходная запись. Цветовая шкала дана в процентах.", scatter),
    PlotSpec(2, 2, "bubble", "Пузырьковая диаграмма с обводкой группы",
             "Цены товаров 1 и 2; размер - цена товара 4; обводкой выделены летние месяцы.", "prices",
             "Площадь круга пропорциональна цене товара 4. Совпадающие координаты не сдвигаются.", bubble),
    PlotSpec(3, 3, "regression", "Линейная регрессия",
             "Связь фондовооруженности и выработки на одного рабочего.", "productivity",
             "Прямая найдена методом наименьших квадратов по 17 записям.", regression),
    PlotSpec(4, 4, "strip", "Полосовая диаграмма (stripplot)",
             "Все 12 месячных цен отдельно для каждого товара.", "prices",
             "Случайный сдвиг затрагивает только горизонтальную позицию (seed=42); цены не меняются.", strip),
    PlotSpec(5, 5, "counts", "Частота совпадения точек",
             "Число месяцев с одинаковыми ценами товаров 1 и 2.", "prices",
             "Число внутри круга и его площадь передают частоту. Сумма всех частот равна 12.", counts),
    PlotSpec(6, 6, "marginal_histograms", "Рассеяние с гистограммами на полях",
             "Связь показателей в центре; распределение каждого из них - сверху и справа.", "productivity",
             "В каждой гистограмме по 5 равных интервалов; частоты охватывают все 17 записей.", marginal_histograms),
    PlotSpec(7, 8, "correlation", "Корреляционная тепловая карта",
             "Коэффициенты Пирсона для пяти показателей; идентификаторы в расчет не входят.", "productivity",
             "Диапазон цвета закреплен от -1 до +1. Расшифровка показателей приведена в README.", correlation),
    PlotSpec(8, 9, "pairwise", "Матрица парных графиков",
             "y1 - выработка работника; y2 - выработка рабочего; x17 - фондовооруженность; x19 - электровооруженность.",
             "productivity", "На диагонали частоты; вне диагонали - исходные пары значений. Шкалы панелей различаются.",
             pairwise, (14, 11)),
    PlotSpec(9, 10, "diverging", "Отклонения от средней выработки",
             "Стандартизированные значения y2: слева от нуля - ниже среднего, справа - выше.", "productivity",
             "z = (y2 - среднее) / s; s - выборочное стандартное отклонение (ddof=1).", diverging),
    PlotSpec(10, 15, "ordered_bars", "Упорядоченная столбчатая диаграмма",
             "Рейтинг 17 исходных записей по выработке на одного рабочего (y2).", "productivity",
             "R01-R17 - уникальные коды строк; № - исходный номер. Обе записи №3 сохранены.", ordered_bars),
    PlotSpec(11, 19, "dumbbell", "Диаграмма «Гантели»",
             "Сопоставление цен января и декабря для одного и того же товара.", "prices",
             "Показаны только начало и конец ряда. Год и единицы цены в исходной таблице не указаны.", dumbbell),
    PlotSpec(12, 20, "histogram", "Гистограмма количественной переменной",
             "Частоты цен: одинаковые интервалы для всех четырех товаров.", "prices",
             "7 общих интервалов шириной 3, от 6 до 27; по 12 наблюдений на каждый товар.", histogram),
    PlotSpec(13, 22, "density", "Оценка плотности (KDE)",
             "Сглаженное распределение цен по 12 месячным наблюдениям каждого товара.", "prices",
             "Гауссово ядро, правило Скотта. Засечки - реальные цены; гладкая кривая не добавляет наблюдений.", density),
    PlotSpec(14, 26, "boxplot", "Диаграмма размаха (boxplot)",
             "Медиана, средние 50% наблюдений и размах цен для каждого товара.", "prices",
             "Усы - до крайних наблюдений в пределах 1,5 IQR от квартилей; отдельные точки - за этими границами.", boxplot),
    PlotSpec(15, 28, "violin", "Скрипичная диаграмма (violinplot)",
             "Форма распределения, медиана и все исходные наблюдения на одном графике.", "prices",
             "Ширина скрипки передает плотность, а не число месяцев. Сглаживание: правило Скотта.", violin),
)


def source_path(dataset: str, project_dir: Path | None = None) -> str:
    """Показывает путь к CSV относительно папки работы, из которой вызван график."""
    base = project_dir if project_dir is not None else DATA_DIR.parent
    relative = os.path.relpath(DATA_DIR / f"{dataset}.csv", start=base)
    # Прямые слеши одинаково читаются в подписи на Windows и Linux.
    return Path(relative).as_posix()


def build_plot(number: int, data: Datasets | None = None, figure: Figure | None = None,
               *, project_dir: Path | None = None) -> Figure:
    """Создает выбранный график или обновляет переданную Figure."""
    spec = next((item for item in PLOTS if item.number == number), None)
    if spec is None:
        raise ValueError(f"Неизвестный график {number}; допустимы номера от 1 до 15.")
    if data is None:
        data = load_data()
    # Стиль действует лишь во время построения и не меняет настройки чужого приложения.
    with mpl.rc_context(STYLE):
        fig = figure if figure is not None else Figure(figsize=spec.figsize)
        fig.clear()
        fig.set_facecolor("white")
        fig.subplots_adjust(left=0.11, right=0.90, bottom=0.18, top=0.81)
        spec.draw(fig, data)
        fig.suptitle(f"{spec.number:02d}. {spec.title}", x=0.075, y=0.965,
                     ha="left", fontsize=20, weight="bold")
        fig.text(0.075, 0.885, spec.description, fontsize=11, color=MUTED, va="top")
        source = source_path(spec.dataset, project_dir)
        fig.text(0.075, 0.065, f"Источник: {source}  |  Пример №{spec.article_number} из статьи Habr",
                 fontsize=9, color=MUTED)
        fig.text(0.075, 0.035, spec.note, fontsize=9, color=MUTED)
    return fig
