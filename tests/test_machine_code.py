"""Проверки байтовых последовательностей варианта 12 и записи результата."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.assembly_parser import load_program
from src.instructions import Instruction
from src.machine_code import (
    encode_instruction, encode_program, format_bytes, write_binary
)


EXAMPLE = Path(__file__).resolve().parents[1] / "examples/specification.json"
EXPECTED = bytes.fromhex("7F 15 00 00 00 05 4B 31 00 00 00 A8 6E 00 00 00")


class TestMachineCode(unittest.TestCase):
    """Сверить кодирование с независимыми образцами спецификации УВМ."""

    def test_specification_bytes(self):
        """Получить каждую из четырёх байтовых последовательностей PDF."""
        cases = (
            (Instruction(31, 171), "7F 15 00 00 00"),
            (Instruction(5), "05"),
            (Instruction(11, 394), "4B 31 00 00 00"),
            (Instruction(8, 885), "A8 6E 00 00 00")
        )
        for instruction, expected in cases:
            with self.subTest(instruction=instruction):
                self.assertEqual(encode_instruction(instruction),
                                 bytes.fromhex(expected))

    def test_zero_operands(self):
        """Не терять пятибайтовую длину при нулевом операнде."""
        for opcode in (31, 11, 8):
            with self.subTest(opcode=opcode):
                self.assertEqual(encode_instruction(Instruction(opcode, 0)),
                                 bytes([opcode, 0, 0, 0, 0]))

    def test_maximum_operands(self):
        """Проверить старшие биты допустимых полей и нулевые биты заполнения."""
        cases = (
            (Instruction(31, 2147483647), "FF FF FF FF 0F"),
            (Instruction(11, 268435455), "EB FF FF FF 01"),
            (Instruction(8, 268435455), "E8 FF FF FF 01")
        )
        for instruction, expected in cases:
            with self.subTest(instruction=instruction):
                self.assertEqual(encode_instruction(instruction),
                                 bytes.fromhex(expected))

    def test_invalid_opcode(self):
        """Отклонить неизвестные коды и неправильные типы поля A."""
        for opcode in (0, 32, -1, True, "31", []):
            with self.subTest(opcode=opcode):
                with self.assertRaisesRegex(ValueError, "код A"):
                    encode_instruction(Instruction(opcode, 171))

    def test_read_has_no_operand(self):
        """Запретить поле B у однобайтовой команды чтения."""
        with self.assertRaisesRegex(ValueError, "не предусмотрено"):
            encode_instruction(Instruction(5, 0))

    def test_invalid_operand(self):
        """Проверять представление до упаковки отрицательных и лишних битов."""
        cases = (
            Instruction(31, -1), Instruction(31, 2147483648),
            Instruction(11, 268435456), Instruction(8, None),
            Instruction(8, True)
        )
        for instruction in cases:
            with self.subTest(instruction=instruction):
                with self.assertRaisesRegex(ValueError, "операнд"):
                    encode_instruction(instruction)

    def test_program_order_and_boundaries(self):
        """Сохранить порядок четырёх команд и длины 5, 1, 5, 5 байт."""
        commands = encode_program(load_program(EXAMPLE))
        self.assertEqual(list(map(len, commands)), [5, 1, 5, 5])
        self.assertEqual(b"".join(commands), EXPECTED)

    def test_error_command_number(self):
        """Указать позицию неверной команды во внутреннем представлении."""
        with self.assertRaisesRegex(ValueError, "Команда 2"):
            encode_program([Instruction(5), Instruction(31, -1)])

    def test_write_raw_binary(self):
        """Записать ровно 16 байт без заголовка, текста и разделителей."""
        with TemporaryDirectory() as directory:
            target = Path(directory) / "program.bin"
            size = write_binary(target, encode_program(load_program(EXAMPLE)))
            self.assertEqual(size, 16)
            self.assertEqual(target.stat().st_size, 16)
            self.assertEqual(target.read_bytes(), EXPECTED)

    def test_empty_program(self):
        """Создать файл нулевой длины для пустой исходной программы."""
        with TemporaryDirectory() as directory:
            target = Path(directory) / "empty.bin"
            self.assertEqual(encode_program([]), [])
            self.assertEqual(write_binary(target, []), 0)
            self.assertEqual(target.read_bytes(), b"")

    def test_write_failure(self):
        """Выдать понятную ошибку при отказе записи на диск."""
        with patch("src.machine_code.Path.write_bytes",
                   side_effect=PermissionError):
            with self.assertRaisesRegex(ValueError, "записать бинарный файл"):
                write_binary("program.bin", [b"\x05"])

    def test_byte_format(self):
        """Вывести ведущие нули, заглавные цифры и разделители как в PDF."""
        self.assertEqual(format_bytes(bytes.fromhex("7F 15 00 00 00")),
                         "0x7F, 0x15, 0x00, 0x00, 0x00")
        self.assertEqual(format_bytes(b"\x05"), "0x05")
