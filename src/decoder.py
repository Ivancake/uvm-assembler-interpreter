"""Декодирование одной команды из общей памяти УВМ."""

if __package__:
    from .instructions import Instruction
    from .machine_code import (
        BYTE_ORDER, LONG_COMMAND_BYTES, OPCODE_BITS, SHORT_COMMAND_BYTES,
        SPECS_BY_OPCODE
    )
    from .memory import validate_address
else:
    from instructions import Instruction
    from machine_code import (
        BYTE_ORDER, LONG_COMMAND_BYTES, OPCODE_BITS, SHORT_COMMAND_BYTES,
        SPECS_BY_OPCODE
    )
    from memory import validate_address


OPCODE_MASK = (1 << OPCODE_BITS) - 1


def decode_instruction(memory, position):
    """Декодировать поля A и B по текущему адресу и вернуть длину команды."""
    validate_address(position)
    if position >= memory.program_size:
        raise ValueError("Счётчик команд вышел за границу программы.")
    opcode = memory.read_code_byte(position) & OPCODE_MASK
    if opcode not in SPECS_BY_OPCODE:
        raise ValueError(
            f"Неизвестный код команды A={opcode}, адрес {position}."
        )
    spec = SPECS_BY_OPCODE[opcode]
    size = SHORT_COMMAND_BYTES
    if spec.operand_name is not None:
        size = LONG_COMMAND_BYTES
    end = position + size
    if end > memory.program_size:
        raise ValueError(f"Неполная команда по адресу {position}.")
    data = bytes(memory.read_code_byte(index) for index in range(position, end))
    value = int.from_bytes(data, BYTE_ORDER)
    if value >> (OPCODE_BITS + spec.operand_bits):
        raise ValueError(f"Ненулевые резервные биты команды, адрес {position}.")
    operand = None if spec.operand_name is None else value >> OPCODE_BITS
    return Instruction(opcode, operand), size
