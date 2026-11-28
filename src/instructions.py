"""Описание команд УВМ варианта 12 и промежуточного представления."""

from dataclasses import dataclass
from typing import Optional


LOAD_CONST_OPCODE = 31
READ_MEM_OPCODE = 5
WRITE_MEM_OPCODE = 11
POW_OPCODE = 8
CONSTANT_BITS = 31
ADDRESS_BITS = 28
MIN_OPERAND = 0


@dataclass(frozen=True)
class CommandSpec:
    """Код команды, имя операнда в JSON и разрядность поля B."""

    opcode: int
    operand_name: Optional[str] = None
    operand_bits: int = 0


@dataclass(frozen=True)
class Instruction:
    """Поля A и B одной проверенной команды; у read_mem поля B нет."""

    a: int
    b: Optional[int] = None


COMMAND_SPECS = {
    "load_const": CommandSpec(LOAD_CONST_OPCODE, "value", CONSTANT_BITS),
    "read_mem": CommandSpec(READ_MEM_OPCODE),
    "write_mem": CommandSpec(WRITE_MEM_OPCODE, "address", ADDRESS_BITS),
    "pow": CommandSpec(POW_OPCODE, "address", ADDRESS_BITS),
}


def format_instruction(instruction):
    """Вывести поля команды в формате тестов из спецификации УВМ."""
    if instruction.b is None:
        return f"(A={instruction.a})"
    return f"(A={instruction.a}, B={instruction.b})"
