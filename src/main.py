"""Командная строка ассемблера УВМ: этап 2 практической работы 3."""

import argparse
from pathlib import Path
import sys

if __package__:
    from .assembly_parser import load_program
    from .machine_code import encode_program, format_bytes, write_binary
else:
    from assembly_parser import load_program
    from machine_code import encode_program, format_bytes, write_binary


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


def paths_match(first, second):
    """Проверить совпадение путей, включая символические и жёсткие ссылки."""
    if first.resolve() == second.resolve():
        return True
    return first.exists() and first.samefile(second)


def validate_output_path(value, source):
    """Проверить путь результата и защитить исходник от перезаписи."""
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
        if paths_match(path, Path(source)):
            raise ValueError("--output: результат совпадает с исходным файлом.")
    except OSError as error:
        raise ValueError("--output: некорректный путь результата.") from error


def parse_args(argv=None):
    """Прочитать пути исходника и результата, а также тестовый режим."""
    parser = argparse.ArgumentParser(
        description="Ассемблер УВМ, вариант 12: этап 2.",
        allow_abbrev=False
    )
    parser.add_argument(
        "--input", required=True, help="Путь к исходной JSON-программе"
    )
    parser.add_argument(
        "--output", required=True, help="Путь бинарного файла результата"
    )
    parser.add_argument(
        "--test-mode", action="store_true", help="Вывести байты каждой команды"
    )
    args = parser.parse_args(argv)
    try:
        validate_input_path(args.input)
        validate_output_path(args.output, args.input)
    except ValueError as error:
        parser.error(str(error))
    return args


def main(argv=None):
    """Сформировать машинный код, записать файл и вывести размер результата."""
    args = parse_args(argv)
    try:
        program = load_program(args.input)
        commands = encode_program(program)
        size = write_binary(args.output, commands)
    except ValueError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return DATA_ERROR
    print(f"Размер бинарного файла: {size} байт.")
    if args.test_mode:
        for command in commands:
            print(format_bytes(command))
    return SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
