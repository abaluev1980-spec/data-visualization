"""Сохранение пятнадцати визуализаций: python main.py. Подробности - в readme.md."""

import argparse
from pathlib import Path
import sys


def parse_arguments() -> argparse.Namespace:
    """Разбирает параметры: выбранные графики, форматы, папку и показ окон."""
    parser = argparse.ArgumentParser(description="15 визуализаций по двум учебным таблицам.")
    parser.add_argument("--plots", nargs="+", type=int, choices=range(1, 16),
                        help="Номера графиков, например --plots 2 7 11. По умолчанию - все 15.")
    parser.add_argument("--formats", nargs="+", choices=("png", "svg"), default=["png", "svg"],
                        help="Форматы изображений. По умолчанию PNG и SVG.")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "outputs",
                        help="Папка результатов; по умолчанию outputs рядом с main.py.")
    parser.add_argument("--show", action="store_true", help="Дополнительно открыть окна графиков.")
    parser.add_argument("--list", action="store_true", help="Показать список графиков и завершить работу.")
    return parser.parse_args()


def main() -> int:
    """Загружает данные, строит графики и выводит папку с результатами."""
    args = parse_arguments()
    import matplotlib
    matplotlib.rcParams["axes.unicode_minus"] = False

    # Без --show графический рабочий стол не нужен, в том числе на Linux по SSH.
    if not args.show:
        matplotlib.use("Agg")
    from lab02 import PLOTS, build_plot, load_data

    if args.list:
        for spec in PLOTS:
            print(f"{spec.number:02d}. {spec.title} (пример {spec.article_number} на Habr)")
        return 0
    try:
        data = load_data()
        args.output.mkdir(parents=True, exist_ok=True)
        selected = dict.fromkeys(args.plots or [spec.number for spec in PLOTS])
        for number in selected:
            spec = next(item for item in PLOTS if item.number == number)
            figure = None
            if args.show:
                import matplotlib.pyplot as plt
                figure = plt.figure(figsize=spec.figsize)
            figure = build_plot(number, data, figure)
            for extension in dict.fromkeys(args.formats):
                path = args.output / f"{number:02d}_{spec.slug}.{extension}"
                # SVG со шрифтами в контурах одинаково выглядит без установленных шрифтов.
                with matplotlib.rc_context({"svg.fonttype": "path"}):
                    figure.savefig(path, dpi=300)
            print(f"Готово: {number:02d} - {spec.title}")
        print(f"Результаты: {args.output.resolve()}")
        if args.show:
            plt.show()
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"Не удалось выполнить работу: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
