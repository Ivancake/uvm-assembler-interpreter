"""Командная строка интерпретатора УВМ: этап 4 практической работы 3."""

import argparse
from pathlib import Path
import sys

if __package__:
    from .main import (
        DATA_ERROR, SUCCESS, validate_input_path, validate_output_path
    )
    from .memory_dump import validate_range, write_dump
    from .virtual_machine import VirtualMachine
else:
    from main import (
        DATA_ERROR, SUCCESS, validate_input_path, validate_output_path
    )
    from memory_dump import validate_range, write_dump
    from virtual_machine import VirtualMachine


def load_binary(path):
    """Прочитать машинный код из бинарного файла."""
    try:
        return Path(path).read_bytes()
    except OSError as error:
        raise ValueError(
            "Не удалось прочитать бинарный файл программы."
        ) from error


def parse_args(argv=None):
    """Прочитать пути программы и XML-дампа и включительный диапазон адресов."""
    parser = argparse.ArgumentParser(
        description="Интерпретатор УВМ, вариант 12: этап 4.",
        allow_abbrev=False
    )
    parser.add_argument(
        "--input", required=True, help="Путь к бинарной программе"
    )
    parser.add_argument(
        "--output", required=True, help="Путь к XML-дампу памяти"
    )
    parser.add_argument(
        "--start", required=True, type=int,
        help="Первый адрес дампа включительно"
    )
    parser.add_argument(
        "--end", required=True, type=int,
        help="Последний адрес дампа включительно"
    )
    args = parser.parse_args(argv)
    try:
        validate_input_path(args.input)
        validate_output_path(args.output, args.input)
        validate_range(args.start, args.end)
    except ValueError as error:
        parser.error(str(error))
    return args


def main(argv=None):
    """Исполнить бинарную программу и сохранить выбранные ячейки памяти."""
    args = parse_args(argv)
    try:
        machine = VirtualMachine(load_binary(args.input))
        memory = machine.run()
        write_dump(args.output, memory, args.start, args.end)
    except ValueError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return DATA_ERROR
    print(f"Выполнено команд: {machine.steps}.")
    print(f"Дамп памяти записан: {args.output}")
    return SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
