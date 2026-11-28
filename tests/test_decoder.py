"""Проверки чтения полей команд из общей памяти УВМ."""

import unittest

from src.decoder import decode_instruction
from src.instructions import Instruction
from src.memory import Memory


class TestDecoder(unittest.TestCase):
    """Сверить декодирование с байтами PDF и повреждёнными программами."""

    def test_specification_bytes(self):
        """Декодировать все команды PDF с правильными смещениями и длинами."""
        memory = Memory(bytes.fromhex(
            "7F 15 00 00 00 05 4B 31 00 00 00 A8 6E 00 00 00"
        ))
        cases = (
            (0, Instruction(31, 171), 5), (5, Instruction(5), 1),
            (6, Instruction(11, 394), 5), (11, Instruction(8, 885), 5)
        )
        for position, instruction, size in cases:
            with self.subTest(position=position):
                self.assertEqual(decode_instruction(memory, position),
                                 (instruction, size))

    def test_maximum_operands(self):
        """Извлечь старшие допустимые биты константы и адреса."""
        cases = (
            ("FF FF FF FF 0F", Instruction(31, 2147483647)),
            ("EB FF FF FF 01", Instruction(11, 268435455)),
            ("E8 FF FF FF 01", Instruction(8, 268435455))
        )
        for data, instruction in cases:
            with self.subTest(data=data):
                self.assertEqual(decode_instruction(Memory(
                    bytes.fromhex(data)), 0), (instruction, 5))

    def test_unknown_opcode(self):
        """Сообщить код и позицию неизвестной команды."""
        with self.assertRaisesRegex(ValueError, "A=0, адрес 0"):
            decode_instruction(Memory(b"\x00"), 0)

    def test_truncated_command(self):
        """Не дополнять неполную машинную команду нулевыми ячейками памяти."""
        data = bytes.fromhex("7F 15 00 00 00")
        for size in range(1, 5):
            with self.subTest(size=size):
                with self.assertRaisesRegex(ValueError, "Неполная команда"):
                    decode_instruction(Memory(data[:size]), 0)

    def test_reserved_bits(self):
        """Отклонить заполнение битов за пределами полей A и B."""
        cases = ("25", "1F 00 00 00 10", "0B 00 00 00 02", "08 00 00 00 02")
        for data in cases:
            with self.subTest(data=data):
                with self.assertRaisesRegex(ValueError, "резервные биты"):
                    decode_instruction(Memory(bytes.fromhex(data)), 0)

    def test_position_outside_program(self):
        """Не декодировать нулевые ячейки за концом исходного кода."""
        with self.assertRaisesRegex(ValueError, "границу программы"):
            decode_instruction(Memory(b"\x05"), 1)

    def test_modified_code_is_visible(self):
        """Декодировать изменённый операнд непосредственно из общей памяти."""
        memory = Memory(bytes.fromhex("1F 01 00 00 00"))
        self.assertEqual(decode_instruction(memory, 0), (Instruction(31, 8), 5))
        memory.write(1, 2)
        self.assertEqual(decode_instruction(memory, 0),
                         (Instruction(31, 16), 5))

    def test_nonbyte_command_cell(self):
        """Не усекать до байта большое целое, записанное поверх команды."""
        memory = Memory(b"\x05")
        memory.write(0, 1024)
        with self.assertRaisesRegex(ValueError, "не содержит байт"):
            decode_instruction(memory, 0)
