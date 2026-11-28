"""Цикл интерпретации и базовые операции УВМ варианта 12."""

if __package__:
    from .decoder import decode_instruction
    from .instructions import (
        LOAD_CONST_OPCODE, READ_MEM_OPCODE, WRITE_MEM_OPCODE
    )
    from .memory import Memory
else:
    from decoder import decode_instruction
    from instructions import (
        LOAD_CONST_OPCODE, READ_MEM_OPCODE, WRITE_MEM_OPCODE
    )
    from memory import Memory


class VirtualMachine:
    """Выполнять программу с аккумулятором, счётчиком и общей памятью."""

    def __init__(self, program):
        """Загрузить код и установить начальные значения регистров в ноль."""
        self.memory = Memory(program)
        self.accumulator = 0
        self.pc = 0
        self.steps = 0

    def execute(self, instruction):
        """Выполнить загрузку константы, чтение или запись общей памяти."""
        if instruction.a == LOAD_CONST_OPCODE:
            self.accumulator = instruction.b
        elif instruction.a == READ_MEM_OPCODE:
            self.accumulator = self.memory.read(self.accumulator)
        elif instruction.a == WRITE_MEM_OPCODE:
            self.memory.write(instruction.b, self.accumulator)
        else:
            raise ValueError("Выполнение pow() будет реализовано на этапе 4.")

    def run(self):
        """Декодировать и исполнять команды до конца загруженной программы."""
        while self.pc < self.memory.program_size:
            instruction, size = decode_instruction(self.memory, self.pc)
            self.execute(instruction)
            self.pc += size
            self.steps += 1
        return self.memory
