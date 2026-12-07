"""Сохранение выбранного графика с качеством, не зависящим от размера окна."""

from pathlib import Path
import tempfile

import matplotlib as mpl
from matplotlib.figure import Figure

from .catalog import Datasets, PlotSpec, build_plot


def export_path(filename: str, selected_filter: str) -> Path:
    """Определяет PNG/SVG по расширению; если его нет - по фильтру диалога."""
    path = Path(filename)
    if not path.suffix:
        path = path.with_suffix(".svg" if "*.svg" in selected_filter else ".png")
    if path.suffix.lower() not in (".png", ".svg"):
        raise ValueError("Укажите имя файла с расширением .png или .svg.")
    return path


def save_plot(spec: PlotSpec, data: Datasets, displayed: Figure, path: Path) -> None:
    """Сохраняет текущие границы осей в полном размере исходного графика."""
    extension = path.suffix.lower().lstrip(".")
    if extension not in ("png", "svg"):
        raise ValueError("Для сохранения доступны только PNG и SVG.")
    # Новая Figure сохраняет исходные шрифты и размеры графика. Оконная Figure
    # остается на экране без мерцания; выбранное пользователем приближение переносится.
    exported = build_plot(spec.number, data)
    if len(exported.axes) != len(displayed.axes):
        raise ValueError("Выбранный график не соответствует отображаемому изображению.")
    for original, target in zip(displayed.axes, exported.axes):
        target.set_xlim(original.get_xlim())
        target.set_ylim(original.get_ylim())
    path.parent.mkdir(parents=True, exist_ok=True)
    # Сначала пишем временный файл рядом с результатом. Если отрисовка не удалась,
    # уже существующее изображение не будет повреждено.
    with tempfile.NamedTemporaryFile(prefix=".lab03-", suffix=path.suffix,
                                     dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with mpl.rc_context({"svg.fonttype": "path", "axes.unicode_minus": False}):
            exported.savefig(temporary, format=extension, dpi=300)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
