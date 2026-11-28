"""Командная строка ассемблера УВМ: этап 1 практической работы 3."""

import argparse
from pathlib import Path
import sys

if __package__:
    from .assembly_parser import load_program
    from .instructions import format_instruction
else:
    from assembly_parser import load_program
    from instructions import format_instruction


SUCCESS = 0
DATA_ERROR = 1


def validate_input_path(value):
    """Проверить существование исходного файла программы."""
    try:
        if not value.strip() or not Path(value).is_file():
            raise ValueError("--input: исходный файл не найден.")
    except OSError as error:
        raise ValueError(
            "--input: не удалось проверить исходный файл."
        ) from error


def validate_output_path(value, source):
    """Проверить путь результата, не создавая файл на первом этапе."""
    if not value.strip() or not value.isprintable():
        raise ValueError(
            "--output: нужен непустой путь без управляющих знаков."
        )
    path = Path(value)
    try:
        if not path.parent.is_dir():
            raise ValueError("--output: родительская папка не существует.")
        if path.exists() and not path.is_file():
            raise ValueError("--output: нужен путь к файлу, а не к папке.")
        if path.resolve() == Path(source).resolve():
            raise ValueError("--output: результат совпадает с исходным файлом.")
    except OSError as error:
        raise ValueError("--output: некорректный путь результата.") from error


def parse_args(argv=None):
    """Прочитать пути исходника и результата, а также тестовый режим."""
    parser = argparse.ArgumentParser(
        description="Ассемблер УВМ, вариант 12: этап 1.",
        allow_abbrev=False
    )
    parser.add_argument(
        "--input", required=True, help="Путь к исходной JSON-программе"
    )
    parser.add_argument(
        "--output", required=True, help="Путь будущего бинарного файла"
    )
    parser.add_argument(
        "--test-mode", action="store_true", help="Вывести поля команд A и B"
    )
    args = parser.parse_args(argv)
    try:
        validate_input_path(args.input)
        validate_output_path(args.output, args.input)
    except ValueError as error:
        parser.error(str(error))
    return args


def main(argv=None):
    """Разобрать программу, вывести поля и вернуть код завершения."""
    args = parse_args(argv)
    try:
        program = load_program(args.input)
    except ValueError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return DATA_ERROR
    if args.test_mode:
        for instruction in program:
            print(format_instruction(instruction))
    else:
        print(f"Команд разобрано: {len(program)}")
    return SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
