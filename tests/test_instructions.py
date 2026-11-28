"""Проверки формата полей и значений, используемого на этапе 1."""

import unittest

from src.instructions import Instruction, format_instruction


class TestInstructionFields(unittest.TestCase):
    """Проверить текст тестового режима по образцам спецификации."""

    def test_specification_fields(self):
        """Сформировать точно такие же поля A и B, как в PDF."""
        cases = (
            (Instruction(31, 171), "(A=31, B=171)"),
            (Instruction(5), "(A=5)"),
            (Instruction(11, 394), "(A=11, B=394)"),
            (Instruction(8, 885), "(A=8, B=885)")
        )
        for instruction, expected in cases:
            with self.subTest(instruction=instruction):
                self.assertEqual(format_instruction(instruction), expected)

    def test_zero_is_an_operand(self):
        """Не путать нулевое поле B с отсутствующим полем команды."""
        self.assertEqual(format_instruction(Instruction(31, 0)), "(A=31, B=0)")
