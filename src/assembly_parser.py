"""Чтение JSON-ассемблера и перевод команд в поля A и B."""

import json
from pathlib import Path

if __package__:
    from .instructions import COMMAND_SPECS, MIN_OPERAND, Instruction
else:
    from instructions import COMMAND_SPECS, MIN_OPERAND, Instruction


def unique_object(pairs):
    """Прочитать JSON-объект, запретив повторяющиеся имена полей."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Повтор поля JSON: {key}.")
        result[key] = value
    return result


def validate_operand(value, bits, number):
    """Проверить беззнаковое целое с учётом разрядности поля B."""
    if type(value) is not int:
        raise ValueError(f"Команда {number}: операнд должен быть целым числом.")
    limit = 1 << bits
    if not MIN_OPERAND <= value < limit:
        raise ValueError(
            f"Команда {number}: операнд должен быть от "
            f"{MIN_OPERAND} до {limit - 1}."
        )


def parse_command(value, number):
    """Проверить имя и поля одной команды и создать объект Instruction."""
    if not isinstance(value, dict):
        raise ValueError(f"Команда {number}: ожидается объект JSON.")
    name = value.get("command")
    if not isinstance(name, str) or name not in COMMAND_SPECS:
        raise ValueError(f"Команда {number}: неизвестное имя команды {name!r}.")
    spec = COMMAND_SPECS[name]
    expected = {"command"}
    if spec.operand_name is not None:
        expected.add(spec.operand_name)
    if set(value) != expected:
        fields = ", ".join(sorted(expected))
        raise ValueError(f"Команда {number}: ожидаются ровно поля {fields}.")
    if spec.operand_name is None:
        return Instruction(spec.opcode)
    operand = value[spec.operand_name]
    validate_operand(operand, spec.operand_bits, number)
    return Instruction(spec.opcode, operand)


def parse_program(text):
    """Преобразовать JSON-массив команд в список внутренних объектов."""
    try:
        commands = json.loads(text, object_pairs_hook=unique_object)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Некорректный JSON: строка {error.lineno}, "
            f"столбец {error.colno}."
        ) from error
    if not isinstance(commands, list):
        raise ValueError("Программа должна быть массивом JSON.")
    return [
        parse_command(command, number)
        for number, command in enumerate(commands, start=1)
    ]


def load_program(path):
    """Прочитать исходный файл в UTF-8, включая файлы с меткой BOM."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise ValueError(
            "Не удалось прочитать исходный файл: проверьте доступ и UTF-8."
        ) from error
    return parse_program(text)
