"""Кодирование команд варианта 12 и запись двоичного результата."""

from pathlib import Path

if __package__:
    from .assembly_parser import validate_operand
    from .instructions import COMMAND_SPECS
else:
    from assembly_parser import validate_operand
    from instructions import COMMAND_SPECS


OPCODE_BITS = 5
SHORT_COMMAND_BYTES = 1
LONG_COMMAND_BYTES = 5
BYTE_ORDER = "little"
SPECS_BY_OPCODE = {spec.opcode: spec for spec in COMMAND_SPECS.values()}


def encode_instruction(instruction, number=1):
    """Упаковать A в младшие пять бит, B выше и записать младший байт первым."""
    if type(instruction.a) is not int or instruction.a not in SPECS_BY_OPCODE:
        raise ValueError(f"Команда {number}: неизвестный код A.")
    spec = SPECS_BY_OPCODE[instruction.a]
    if spec.operand_name is None:
        if instruction.b is not None:
            raise ValueError(f"Команда {number}: поле B не предусмотрено.")
        return instruction.a.to_bytes(SHORT_COMMAND_BYTES, BYTE_ORDER)
    validate_operand(instruction.b, spec.operand_bits, number)
    value = instruction.a | (instruction.b << OPCODE_BITS)
    return value.to_bytes(LONG_COMMAND_BYTES, BYTE_ORDER)


def encode_program(program):
    """Закодировать все команды, сохранив их порядок и границы."""
    return [
        encode_instruction(instruction, number)
        for number, instruction in enumerate(program, start=1)
    ]


def write_binary(path, commands):
    """Соединить команды без разделителей, записать файл и вернуть размер."""
    data = b"".join(commands)
    try:
        Path(path).write_bytes(data)
    except OSError as error:
        raise ValueError(
            "Не удалось записать бинарный файл: проверьте путь и доступ."
        ) from error
    return len(data)


def format_bytes(data):
    """Подготовить байты команды в шестнадцатеричном формате тестов PDF."""
    return ", ".join(f"0x{value:02X}" for value in data)
