"""Запуск четвертой работы: анимация цен, GIF и итоговый PNG."""

import argparse
from pathlib import Path
import sys


def parse_arguments() -> argparse.Namespace:
    """Читает параметры запуска и проверяет длительность одного месяца."""
    parser = argparse.ArgumentParser(description="Анимация цен четырех товаров по месяцам.")
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).resolve().parent / "outputs",
        help="Папка для GIF и PNG. По умолчанию outputs рядом с main.py.",
    )
    parser.add_argument(
        "--interval", type=int, default=800,
        help="Длительность месяца в мс: от 100 до 5000, кратно 10. По умолчанию 800.",
    )
    parser.add_argument("--show", action="store_true", help="После сохранения показать анимацию в окне.")
    args = parser.parse_args()
    if not 100 <= args.interval <= 5000 or args.interval % 10:
        parser.error("--interval должен быть от 100 до 5000 мс и делиться на 10.")
    return args


def main() -> int:
    """Загружает CSV, сохраняет результат и при необходимости открывает окно."""
    args = parse_arguments()
    try:
        import matplotlib

        # Для сохранения файлов не нужен графический рабочий стол.
        matplotlib.use("Agg")
        from price_animation import PriceAnimation, load_prices

        months, prices = load_prices()
        chart = PriceAnimation(months, prices, args.interval)
        gif_path, png_path = chart.save(args.output)
        print(f"GIF: {gif_path.resolve()}")
        print(f"PNG: {png_path.resolve()}")

        if args.show:
            # Окно создается после экспорта: готовые файлы уже сохранены.
            matplotlib.use("TkAgg")
            import matplotlib.pyplot as plt
            from tkinter import TclError

            try:
                figure = plt.figure(figsize=(12.8, 7.2))
                figure.canvas.manager.set_window_title("Лабораторная №4 - Изменение цен")
                # Ссылка на preview сохраняет анимацию до закрытия окна.
                preview = PriceAnimation(months, prices, args.interval, figure=figure)
                plt.show()
            except TclError as error:
                raise OSError("GIF и PNG сохранены. Для окна проверьте Tkinter и графическую сессию.") from error
        return 0
    except ImportError as error:
        print(f"Не удалось загрузить библиотеку: {error}. Проверьте установку по README.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"Не удалось выполнить работу: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
