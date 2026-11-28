"""Проверки CLI интерпретатора и полного цикла JSON → байты → XML."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from src.assembly_parser import load_program
from src.interpreter import main, parse_args
from src.machine_code import encode_program
from src.main import DATA_ERROR, SUCCESS, main as assemble_main
from src.memory import MEMORY_SIZE


CLI_ERROR = 2
EXAMPLE = Path(__file__).resolve().parents[1] / "examples/copy_array.json"
POW_EXAMPLE = EXAMPLE.with_name("pow.json")


class TestInterpreterCli(unittest.TestCase):
    """Проверить выполнение программы, XML-результат и диагностику ошибок."""

    def command_args(self, directory, data=None):
        """Подготовить отдельную бинарную программу и путь XML для теста."""
        if data is None:
            data = b"".join(encode_program(load_program(EXAMPLE)))
        source = Path(directory) / "program.bin"
        source.write_bytes(data)
        return [
            "--input", str(source), "--output",
            str(Path(directory) / "dump.xml"),
            "--start", "200", "--end", "212"
        ]

    def invoke(self, args):
        """Выполнить интерпретатор и перехватить стандартные потоки."""
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = main(args)
        return code, output.getvalue(), errors.getvalue()

    def assert_cli_error(self, args, message):
        """Проверить ошибку аргументов без запуска виртуальной машины."""
        with redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit) as result:
                parse_args(args)
        self.assertEqual(result.exception.code, CLI_ERROR)
        self.assertIn(message, errors.getvalue())

    def test_copy_array_dump(self):
        """Сохранить исходный и скопированный массив в XML-дампе."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            code, output, errors = self.invoke(args)
            root = ET.parse(args[3]).getroot()
        self.assertEqual(code, SUCCESS)
        self.assertEqual(errors, "")
        self.assertIn("Выполнено команд: 15.", output)
        self.assertEqual(root.attrib, {"start": "200", "end": "212"})
        cells = {int(cell.attrib["address"]): int(cell.text) for cell in root}
        self.assertEqual([cells[i] for i in range(200, 203)], [7, 11, 13])
        self.assertEqual([cells[i] for i in range(210, 213)], [7, 11, 13])
        self.assertTrue(all(cells[i] == 0 for i in range(203, 210)))

    def test_assembler_to_interpreter(self):
        """Пройти оба настоящих CLI от исходного JSON до итогового XML."""
        with TemporaryDirectory() as directory:
            binary = Path(directory) / "copy.bin"
            output = Path(directory) / "copy.xml"
            with redirect_stdout(io.StringIO()):
                status = assemble_main([
                    "--input", str(EXAMPLE), "--output", str(binary)
                ])
            self.assertEqual(status, SUCCESS)
            self.assertEqual(binary.stat().st_size, 63)
            code, _, errors = self.invoke([
                "--input", str(binary), "--output", str(output),
                "--start", "210", "--end", "212"
            ])
            cells = list(ET.parse(output).getroot())
        self.assertEqual(code, SUCCESS)
        self.assertEqual(errors, "")
        self.assertEqual([int(cell.text) for cell in cells], [7, 11, 13])

    def test_required_options(self):
        """Потребовать оба пути и обе границы диапазона дампа."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            for option in ("--input", "--output", "--start", "--end"):
                with self.subTest(option=option):
                    changed = args.copy()
                    position = changed.index(option)
                    del changed[position:position + 2]
                    self.assert_cli_error(changed, option)

    def test_invalid_range(self):
        """Проверить порядок, типы и допустимые пределы диапазона."""
        cases = (
            ("-1", "212", "Адрес памяти"),
            ("213", "212", "Конец диапазона"),
            ("200", str(MEMORY_SIZE), "Адрес памяти"),
            ("bad", "212", "--start"), ("200", "bad", "--end")
        )
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            for start, end, error in cases:
                with self.subTest(start=start, end=end):
                    changed = args.copy()
                    changed[5], changed[7] = start, end
                    self.assert_cli_error(changed, error)

    def test_invalid_paths(self):
        """Отклонить отсутствующий исходник, папки и совпадение путей."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            cases = (
                (1, str(Path(directory) / "missing.bin"), "--input"),
                (1, directory, "--input"), (3, directory, "--output"),
                (3, args[1], "--output"),
                (3, str(Path(directory) / "missing/dump.xml"), "--output")
            )
            for position, value, error in cases:
                with self.subTest(value=value):
                    changed = args.copy()
                    changed[position] = value
                    self.assert_cli_error(changed, error)

    def test_unknown_options(self):
        """Не принимать параметры ассемблера и сокращённые имена опций."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            for option in ("--test-mode", "--sta", "--unknown"):
                with self.subTest(option=option):
                    self.assert_cli_error(args + [option], option)

    def test_invalid_machine_code(self):
        """Не создавать XML при ошибке в машинной команде."""
        for data in (b"\x00", b"\x1f", b"\x25"):
            with self.subTest(data=data):
                with TemporaryDirectory() as directory:
                    args = self.command_args(directory, data)
                    code, output, errors = self.invoke(args)
                    self.assertFalse(Path(args[3]).exists())
                self.assertEqual(code, DATA_ERROR)
                self.assertEqual(output, "")
                self.assertIn("Ошибка:", errors)
                self.assertNotIn("Traceback", errors)

    def test_pow_result_in_dump(self):
        """Исполнить тестовую программу pow и сохранить результат в XML."""
        data = b"".join(encode_program(load_program(POW_EXAMPLE)))
        with TemporaryDirectory() as directory:
            args = self.command_args(directory, data)
            code, output, errors = self.invoke(args)
            root = ET.parse(args[3]).getroot()
        self.assertEqual(code, SUCCESS)
        self.assertEqual(errors, "")
        self.assertIn("Выполнено команд: 5.", output)
        cells = {int(cell.attrib["address"]): int(cell.text) for cell in root}
        self.assertEqual(cells[200], 3)
        self.assertEqual(cells[201], 8)

    def test_invalid_program_preserves_existing_dump(self):
        """Не заменять прежний дамп при ошибке исполнения программы."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory, b"\x00")
            target = Path(args[3])
            target.write_bytes(b"previous dump")
            code, _, _ = self.invoke(args)
            self.assertEqual(code, DATA_ERROR)
            self.assertEqual(target.read_bytes(), b"previous dump")

    def test_empty_program(self):
        """Исполнить ноль команд и сохранить нулевые значения диапазона."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory, b"")
            code, output, errors = self.invoke(args)
            cells = list(ET.parse(args[3]).getroot())
        self.assertEqual(code, SUCCESS)
        self.assertEqual(errors, "")
        self.assertIn("Выполнено команд: 0.", output)
        self.assertTrue(all(cell.text == "0" for cell in cells))

    def test_read_failure(self):
        """Преобразовать ошибку чтения бинарного файла в код завершения 1."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            with patch("src.interpreter.Path.read_bytes",
                       side_effect=PermissionError):
                code, output, errors = self.invoke(args)
        self.assertEqual(code, DATA_ERROR)
        self.assertEqual(output, "")
        self.assertIn("прочитать бинарный файл", errors)

    def test_dump_write_failure(self):
        """Не сообщать об успехе, если XML не удалось записать."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            with patch("src.memory_dump.ET.ElementTree.write",
                       side_effect=PermissionError):
                code, output, errors = self.invoke(args)
        self.assertEqual(code, DATA_ERROR)
        self.assertEqual(output, "")
        self.assertIn("XML-дамп", errors)

    def test_paths_with_spaces(self):
        """Разрешить пути с пробелами в аргументах интерпретатора."""
        with TemporaryDirectory(prefix="uvm interpreter ") as directory:
            args = self.command_args(directory)
            settings = parse_args(args)
            self.assertEqual(settings.input, args[1])
            self.assertEqual(settings.start, 200)

    def test_help(self):
        """Показать справку интерпретатора без обязательных путей."""
        with redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as result:
                parse_args(["--help"])
        self.assertEqual(result.exception.code, SUCCESS)
        for option in ("--input", "--output", "--start", "--end"):
            self.assertIn(option, output.getvalue())
