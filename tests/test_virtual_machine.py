"""Проверки исполнения базовых команд и программы копирования массива."""

from pathlib import Path
import unittest

from src.assembly_parser import load_program
from src.instructions import Instruction
from src.machine_code import encode_program
from src.memory import MEMORY_SIZE
from src.virtual_machine import VirtualMachine


EXAMPLE = Path(__file__).resolve().parents[1] / "examples/copy_array.json"


def machine_for(instructions):
    """Загрузить последовательность полей команд в настоящем машинном виде."""
    return VirtualMachine(b"".join(encode_program(instructions)))


class TestVirtualMachine(unittest.TestCase):
    """Проверить аккумулятор, адресацию и единство памяти команд и данных."""

    def test_copy_array(self):
        """Инициализировать и скопировать массив из 200–202 в 210–212."""
        machine = machine_for(load_program(EXAMPLE))
        memory = machine.run()
        self.assertEqual([memory.read(i) for i in range(200, 203)], [7, 11, 13])
        self.assertEqual([memory.read(i) for i in range(210, 213)], [7, 11, 13])
        self.assertEqual(machine.pc, 63)
        self.assertEqual(machine.steps, 15)
        self.assertEqual(machine.accumulator, 13)

    def test_initial_registers_and_empty_program(self):
        """Начать с нулевых регистров и завершить пустую программу."""
        machine = VirtualMachine(b"")
        self.assertEqual(machine.accumulator, 0)
        machine.run()
        self.assertEqual(machine.pc, 0)
        self.assertEqual(machine.steps, 0)

    def test_read_unwritten_cell(self):
        """Прочитать ноль из ещё не заполненной ячейки данных."""
        machine = machine_for([Instruction(31, 200), Instruction(5)])
        machine.run()
        self.assertEqual(machine.accumulator, 0)

    def test_read_code_as_data(self):
        """Прочитать код команды из нулевой ячейки через аккумулятор."""
        machine = VirtualMachine(b"\x05")
        machine.run()
        self.assertEqual(machine.accumulator, 5)

    def test_large_data_value(self):
        """Загрузить, сохранить и прочитать значение больше одного байта."""
        machine = machine_for([
            Instruction(31, 123456), Instruction(11, 200),
            Instruction(31, 200), Instruction(5), Instruction(11, 201)
        ])
        memory = machine.run()
        self.assertEqual(machine.accumulator, 123456)
        self.assertEqual(memory.read(200), 123456)
        self.assertEqual(memory.read(201), 123456)

    def test_code_modification_changes_next_instruction(self):
        """Изменить байт следующей команды и исполнить обновлённый операнд."""
        machine = machine_for([
            Instruction(31, 2), Instruction(11, 11), Instruction(31, 8)
        ])
        machine.run()
        self.assertEqual(machine.memory.read(11), 2)
        self.assertEqual(machine.accumulator, 16)

    def test_write_and_read_code_cell_as_integer(self):
        """Перезаписать уже исполненный код большим целым и прочитать данные."""
        machine = machine_for([
            Instruction(31, 512), Instruction(11, 0),
            Instruction(31, 0), Instruction(5)
        ])
        machine.run()
        self.assertEqual(machine.memory.read(0), 512)
        self.assertEqual(machine.accumulator, 512)

    def test_last_memory_address(self):
        """Записать и прочитать значение по максимальному адресу памяти."""
        machine = machine_for([
            Instruction(31, 44), Instruction(11, MEMORY_SIZE - 1),
            Instruction(31, MEMORY_SIZE - 1), Instruction(5)
        ])
        machine.run()
        self.assertEqual(machine.accumulator, 44)

    def test_read_address_outside_memory(self):
        """Остановиться до увеличения счётчика при неверном адресе чтения."""
        machine = machine_for([Instruction(31, MEMORY_SIZE), Instruction(5)])
        with self.assertRaisesRegex(ValueError, "Адрес памяти"):
            machine.run()
        self.assertEqual(machine.pc, 5)
        self.assertEqual(machine.steps, 1)

    def test_pow_uses_memory_exponent(self):
        """Возвести аккумулятор в степень содержимого ячейки B."""
        machine = machine_for([Instruction(31, 2), Instruction(8, 200)])
        machine.memory.write(200, 3)
        machine.run()
        self.assertEqual(machine.accumulator, 8)
        self.assertEqual(machine.memory.read(200), 3)
        self.assertEqual(machine.pc, 10)
        self.assertEqual(machine.steps, 2)
