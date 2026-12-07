"""Запуск программы: python main.py. Команды для Windows и Linux есть в README."""

import argparse
import sys


def main() -> int:
    """Проверяет параметры и запускает приложение Qt."""
    parser = argparse.ArgumentParser(description="Лабораторная №3: 15 графиков в интерфейсе PySide6.")
    parser.add_argument("--plot", type=int, choices=range(1, 16), default=1,
                        help="Номер графика при открытии окна; по умолчанию 1.")
    args = parser.parse_args()
    try:
        from lab03.window import run_application
        return run_application(args.plot)
    except ImportError as error:
        print(f"Не удалось загрузить зависимости: {error}\n"
              "Установите пакеты из requirements.txt в папке этой работы "
              "по инструкции README.", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError) as error:
        print(f"Не удалось открыть лабораторную: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
