"""Проверки диапазона и формата итогового XML-дампа памяти."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from src.memory import MEMORY_SIZE, Memory
from src.memory_dump import create_dump, validate_range, write_dump


class TestMemoryDump(unittest.TestCase):
    """Проверить содержимое XML и обработку некорректных диапазонов."""

    def test_inclusive_range_and_zero_cells(self):
        """Включить обе границы и нули в возрастающем порядке адресов."""
        memory = Memory()
        memory.write(200, 7)
        memory.write(202, 13)
        root = create_dump(memory, 200, 202).getroot()
        self.assertEqual(root.tag, "memory")
        self.assertEqual(root.attrib, {"start": "200", "end": "202"})
        self.assertEqual([(c.attrib["address"], c.text) for c in root], [
            ("200", "7"), ("201", "0"), ("202", "13")
        ])

    def test_single_cell(self):
        """Разрешить диапазон, содержащий ровно одну ячейку."""
        memory = Memory(b"\x05")
        cells = list(create_dump(memory, 0, 0).getroot())
        self.assertEqual(len(cells), 1)
        self.assertEqual(cells[0].text, "5")

    def test_invalid_ranges(self):
        """Запретить обратный диапазон, неверные типы и выход за память."""
        for start, end in ((2, 1), (-1, 1), (0, MEMORY_SIZE), (True, 2)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    validate_range(start, end)

    def test_xml_file(self):
        """Записать XML-декларацию UTF-8 и прочитать созданный дамп обратно."""
        memory = Memory()
        memory.write(200, 123456)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "dump.xml"
            write_dump(path, memory, 200, 200)
            self.assertTrue(path.read_bytes().startswith(b"<?xml"))
            self.assertEqual(ET.parse(path).getroot()[0].text, "123456")

    def test_write_failure(self):
        """Преобразовать отказ записи XML в понятную ошибку приложения."""
        with patch("src.memory_dump.ET.ElementTree.write",
                   side_effect=PermissionError):
            with self.assertRaisesRegex(ValueError, "XML-дамп"):
                write_dump("dump.xml", Memory(), 0, 0)
