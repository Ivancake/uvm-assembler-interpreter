"""Проверки единой памяти команд и данных УВМ."""

import unittest
from unittest.mock import patch

from src.memory import MEMORY_SIZE, Memory


class TestMemory(unittest.TestCase):
    """Проверить адресацию, загрузку кода и целочисленные ячейки."""

    def test_program_and_zero_cells(self):
        """Разместить байты с адреса ноль и обнулить остальную память."""
        memory = Memory(b"\x1f\x00\x02")
        self.assertEqual(memory.program_size, 3)
        self.assertEqual([memory.read(i) for i in range(4)], [31, 0, 2, 0])
        self.assertEqual(memory.read(200), 0)

    def test_extreme_addresses(self):
        """Использовать крайние адреса без выделения огромного списка."""
        memory = Memory()
        memory.write(0, 7)
        memory.write(MEMORY_SIZE - 1, 13)
        self.assertEqual(memory.read(0), 7)
        self.assertEqual(memory.read(MEMORY_SIZE - 1), 13)

    def test_values_are_not_truncated(self):
        """Сохранить целое значение, которое не помещается в байт."""
        memory = Memory()
        memory.write(200, 123456789)
        self.assertEqual(memory.read(200), 123456789)
        memory.write(200, 0)
        self.assertEqual(memory.read(200), 0)

    def test_invalid_addresses(self):
        """Запретить выход за адресное пространство и неверные типы адресов."""
        memory = Memory()
        for address in (-1, MEMORY_SIZE, True, 1.5, "1", None):
            with self.subTest(address=address):
                with self.assertRaises(ValueError):
                    memory.read(address)
                with self.assertRaises(ValueError):
                    memory.write(address, 1)

    def test_invalid_values(self):
        """Не записывать отрицательные, логические и нецелые значения."""
        memory = Memory()
        for value in (-1, True, 1.5, "1", None):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "Значение памяти"):
                    memory.write(200, value)

    def test_command_fetch_requires_a_byte(self):
        """Отличать допустимые целые данные от байтов машинной команды."""
        memory = Memory(b"\xff")
        self.assertEqual(memory.read_code_byte(0), 255)
        memory.write(0, 256)
        self.assertEqual(memory.read(0), 256)
        with self.assertRaisesRegex(ValueError, "не содержит байт"):
            memory.read_code_byte(0)

    def test_invalid_program_type(self):
        """Потребовать байтовый машинный код при загрузке памяти."""
        for program in ("05", [5], None):
            with self.subTest(program=program):
                with self.assertRaisesRegex(ValueError, "байтами"):
                    Memory(program)

    def test_program_capacity(self):
        """Проверить отказ при превышении размера памяти на малом примере."""
        with patch("src.memory.MEMORY_SIZE", 2):
            with self.assertRaisesRegex(ValueError, "не помещается"):
                Memory(b"\x05\x05\x05")
