"""Запуск: python main.py. По умолчанию сохраняются все восемь графиков."""

import argparse
from pathlib import Path
import sys


def parse_arguments():
    """Читает параметры запуска и проверяет номера графиков."""
    parser = argparse.ArgumentParser(description="Восемь визуализаций по курсовой о выборе коммутатора.")
    parser.add_argument("--plots", nargs="+", type=int, choices=range(1, 9),
                        help="Номера графиков: например, --plots 4 7 8. По умолчанию - все.")
    parser.add_argument("--formats", nargs="+", choices=["png", "svg"], default=["png", "svg"],
                        help="Форматы изображений. По умолчанию PNG и SVG.")
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parent / "outputs",
                        help="Папка результатов; по умолчанию outputs рядом с main.py.")
    parser.add_argument("--show", action="store_true", help="Дополнительно открыть окна графиков.")
    parser.add_argument("--list", action="store_true", help="Показать список графиков и завершить работу.")
    return parser.parse_args()


def main() -> int:
    """Загружает данные, сохраняет расчетные таблицы и графики."""
    args = parse_arguments()
    import matplotlib

    # Сохранение работает и на компьютере без графического интерфейса.
    # Для --show Matplotlib самостоятельно выбирает доступный оконный backend.
    if not args.show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from src.model import load_study, scenario_results
    from src.plots import PLOTS, configure_style

    if args.list:
        for number, (_, title, _) in PLOTS.items():
            print(f"{number}. {title}")
        return 0
    try:
        study = load_study()
        configure_style()
        args.output.mkdir(parents=True, exist_ok=True)
        # UTF-8 с BOM удобен для открытия результатов в Excel под Windows.
        study.ranking.to_csv(args.output / "calculated_results.csv", encoding="utf-8-sig", float_format="%.10f")
        scenario_results(study).to_csv(args.output / "scenario_results.csv", index=False,
                                       encoding="utf-8-sig", float_format="%.10f")
        for number in dict.fromkeys(args.plots or PLOTS):
            slug, title, draw = PLOTS[number]
            figure = draw(study)
            for extension in dict.fromkeys(args.formats):
                path = args.output / f"{number:02d}_{slug}.{extension}"
                figure.savefig(path, dpi=300)
            print(f"Готово: {number:02d} - {title}")
            if not args.show:
                plt.close(figure)
        print(f"Результаты: {args.output.resolve()}")
        if args.show:
            plt.show()
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"Не удалось выполнить работу: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
