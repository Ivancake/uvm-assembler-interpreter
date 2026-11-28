"""Проверки языка JSON-ассемблера и разрядности операндов."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.assembly_parser import load_program, parse_program
from src.instructions import ADDRESS_BITS, CONSTANT_BITS, Instruction


EXAMPLE = Path(__file__).resolve().parents[1] / "examples/specification.json"


class TestAssemblyParser(unittest.TestCase):
    """Проверить все команды спецификации и ошибки исходной программы."""

    def test_specification_example(self):
        """Получить все четыре последовательности полей из PDF."""
        self.assertEqual(load_program(EXAMPLE), [
            Instruction(31, 171), Instruction(5),
            Instruction(11, 394), Instruction(8, 885)
        ])

    def test_empty_program(self):
        """Разрешить пустую программу без команд."""
        self.assertEqual(parse_program("[]"), [])

    def test_order_and_repetitions(self):
        """Сохранить порядок, повторяющиеся команды и нулевой операнд."""
        program = [
            {"command": "read_mem"},
            {"command": "load_const", "value": 0},
            {"command": "read_mem"}
        ]
        self.assertEqual(parse_program(json.dumps(program)), [
            Instruction(5), Instruction(31, 0), Instruction(5)
        ])

    def test_operand_boundaries(self):
        """Принять минимальные и максимальные значения полей B."""
        cases = (
            ("load_const", "value", CONSTANT_BITS, 31),
            ("write_mem", "address", ADDRESS_BITS, 11),
            ("pow", "address", ADDRESS_BITS, 8)
        )
        for name, field, bits, opcode in cases:
            for value in (0, (1 << bits) - 1):
                with self.subTest(name=name, value=value):
                    text = json.dumps([{"command": name, field: value}])
                    self.assertEqual(parse_program(text), [
                        Instruction(opcode, value)
                    ])

    def test_operand_out_of_range(self):
        """Отклонить отрицательные значения и переполнение каждого поля."""
        cases = (
            ("load_const", "value", CONSTANT_BITS),
            ("write_mem", "address", ADDRESS_BITS),
            ("pow", "address", ADDRESS_BITS)
        )
        for name, field, bits in cases:
            for value in (-1, 1 << bits):
                with self.subTest(name=name, value=value):
                    text = json.dumps([{"command": name, field: value}])
                    with self.assertRaisesRegex(ValueError, "операнд"):
                        parse_program(text)

    def test_operand_types(self):
        """Отклонить bool, дроби, строки, null и составные значения."""
        for value in (True, False, 1.5, "171", None, [], {}):
            with self.subTest(value=value):
                text = json.dumps([{"command": "load_const", "value": value}])
                with self.assertRaisesRegex(ValueError, "целым числом"):
                    parse_program(text)

    def test_program_must_be_array(self):
        """Отклонить корневые значения JSON, отличные от массива."""
        for value in ({}, None, 12, True, "read_mem"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "массивом"):
                    parse_program(json.dumps(value))

    def test_command_must_be_object(self):
        """Отклонить элементы программы, отличные от объектов команд."""
        for value in (None, 1, True, [], "read_mem"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "объект JSON"):
                    parse_program(json.dumps([value]))

    def test_unknown_command(self):
        """Отклонить неизвестные имена, неверный регистр и тип имени."""
        for name in ("unknown", "READ_MEM", "", None, [], 5):
            with self.subTest(name=name):
                text = json.dumps([{"command": name}])
                with self.assertRaisesRegex(ValueError, "неизвестное имя"):
                    parse_program(text)

    def test_missing_command(self):
        """Сообщить об отсутствии имени команды."""
        with self.assertRaisesRegex(ValueError, "неизвестное имя"):
            parse_program('[{"value": 171}]')

    def test_missing_operand(self):
        """Потребовать операнд для всех команд с полем B."""
        for name in ("load_const", "write_mem", "pow"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "ровно поля"):
                    parse_program(json.dumps([{"command": name}]))

    def test_extra_and_wrong_fields(self):
        """Запретить лишние поля и подмену value полем address."""
        commands = (
            {"command": "read_mem", "address": 1},
            {"command": "load_const", "address": 171},
            {"command": "pow", "address": 885, "value": 2}
        )
        for command in commands:
            with self.subTest(command=command):
                with self.assertRaisesRegex(ValueError, "ровно поля"):
                    parse_program(json.dumps([command]))

    def test_duplicate_fields(self):
        """Не разрешать JSON-парсеру молча заменять повторяющиеся поля."""
        texts = (
            '[{"command":"read_mem","command":"read_mem"}]',
            '[{"command":"load_const","value":1,"value":2}]'
        )
        for text in texts:
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, "Повтор поля"):
                    parse_program(text)

    def test_json_syntax_error(self):
        """Показать строку и столбец синтаксической ошибки JSON."""
        with self.assertRaisesRegex(ValueError, "строка 2, столбец"):
            parse_program('[\n{"command":]')

    def test_command_number_in_error(self):
        """Нумеровать команды с единицы в диагностике ошибки."""
        text = '[{"command":"read_mem"},{"command":"pow","address":-1}]'
        with self.assertRaisesRegex(ValueError, "Команда 2"):
            parse_program(text)

    def test_utf8_bom(self):
        """Прочитать исходник UTF-8 с начальной меткой BOM."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "program.json"
            path.write_text('[{"command":"read_mem"}]', encoding="utf-8-sig")
            self.assertEqual(load_program(path), [Instruction(5)])

    def test_invalid_encoding(self):
        """Объяснить ошибку кодировки без необработанного исключения."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "program.json"
            path.write_bytes(b"\xff\xfe")
            with self.assertRaisesRegex(ValueError, "UTF-8"):
                load_program(path)

    def test_read_failure(self):
        """Преобразовать отказ доступа к исходнику в понятную ошибку."""
        with patch("src.assembly_parser.Path.read_text",
                   side_effect=PermissionError):
            with self.assertRaisesRegex(ValueError, "прочитать"):
                load_program("program.json")
