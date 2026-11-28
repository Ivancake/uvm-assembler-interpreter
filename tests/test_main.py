"""Проверки CLI ассемблера и полного перевода тестовой программы."""

from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.main import DATA_ERROR, SUCCESS, main, parse_args


CLI_ERROR = 2
EXAMPLE = Path(__file__).resolve().parents[1] / "examples/specification.json"


class TestAssemblerCli(unittest.TestCase):
    """Проверить параметры, диагностику и сохранение машинного кода."""

    def command_args(self, directory, text=None):
        """Создать независимые исходник и путь результата для одного теста."""
        source = Path(directory) / "program.json"
        if text is None:
            text = EXAMPLE.read_text(encoding="utf-8")
        source.write_text(text, encoding="utf-8")
        return ["--input", str(source), "--output",
                str(Path(directory) / "result.bin")]

    def invoke(self, args):
        """Выполнить приложение, перехватив стандартные потоки."""
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = main(args)
        return code, output.getvalue(), errors.getvalue()

    def assert_cli_error(self, args, option):
        """Проверить код ошибки параметров и название ошибочной опции."""
        with redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(SystemExit) as result:
                parse_args(args)
        self.assertEqual(result.exception.code, CLI_ERROR)
        self.assertIn(option, errors.getvalue())

    def test_specification_output(self):
        """Вывести размер и байты PDF, записав тот же код в результат."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            code, output, errors = self.invoke(args + ["--test-mode"])
            self.assertEqual(code, SUCCESS)
            self.assertEqual(errors, "")
            self.assertEqual(output.splitlines(), [
                "Размер бинарного файла: 16 байт.",
                "0x7F, 0x15, 0x00, 0x00, 0x00", "0x05",
                "0x4B, 0x31, 0x00, 0x00, 0x00",
                "0xA8, 0x6E, 0x00, 0x00, 0x00"
            ])
            self.assertEqual(Path(args[3]).read_bytes(), bytes.fromhex(
                "7F 15 00 00 00 05 4B 31 00 00 00 A8 6E 00 00 00"
            ))

    def test_normal_mode(self):
        """Сообщить размер записанного файла без тестового вывода байтов."""
        with TemporaryDirectory() as directory:
            code, output, errors = self.invoke(self.command_args(directory))
        self.assertEqual(code, SUCCESS)
        self.assertEqual(output, "Размер бинарного файла: 16 байт.\n")
        self.assertEqual(errors, "")

    def test_output_file_is_replaced(self):
        """Заменить существующий результат новым машинным кодом."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            result = Path(args[3])
            result.write_bytes(b"original result")
            code, _, _ = self.invoke(args + ["--test-mode"])
            self.assertEqual(code, SUCCESS)
            self.assertEqual(result.read_bytes(), bytes.fromhex(
                "7F 15 00 00 00 05 4B 31 00 00 00 A8 6E 00 00 00"
            ))

    def test_invalid_json(self):
        """Вывести ошибку содержимого в stderr и завершиться с кодом 1."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory, "[")
            code, output, errors = self.invoke(args + ["--test-mode"])
        self.assertEqual(code, DATA_ERROR)
        self.assertEqual(output, "")
        self.assertIn("Ошибка: Некорректный JSON", errors)
        self.assertNotIn("Traceback", errors)

    def test_no_partial_program_output(self):
        """Проверить весь исходник до вывода первой ассемблированной команды."""
        text = '[{"command":"read_mem"},{"command":"unknown"}]'
        with TemporaryDirectory() as directory:
            args = self.command_args(directory, text)
            code, output, errors = self.invoke(args + ["--test-mode"])
        self.assertEqual(code, DATA_ERROR)
        self.assertEqual(output, "")
        self.assertIn("Команда 2", errors)

    def test_invalid_source_preserves_output(self):
        """Сохранить прежний результат при ошибке в исходной программе."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory, '[{"command":"unknown"}]')
            result = Path(args[3])
            result.write_bytes(b"previous result")
            code, _, _ = self.invoke(args)
            self.assertEqual(code, DATA_ERROR)
            self.assertEqual(result.read_bytes(), b"previous result")

    def test_empty_binary_output(self):
        """Создать пустой файл и вывести нулевой размер для пустого JSON."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory, "[]")
            code, output, errors = self.invoke(args + ["--test-mode"])
            self.assertEqual(code, SUCCESS)
            self.assertEqual(output, "Размер бинарного файла: 0 байт.\n")
            self.assertEqual(errors, "")
            self.assertEqual(Path(args[3]).read_bytes(), b"")

    def test_write_failure(self):
        """Не выводить сообщение об успехе, если бинарный файл не записан."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            with patch("src.machine_code.Path.write_bytes",
                       side_effect=PermissionError):
                code, output, errors = self.invoke(args + ["--test-mode"])
        self.assertEqual(code, DATA_ERROR)
        self.assertEqual(output, "")
        self.assertIn("записать бинарный файл", errors)
        self.assertNotIn("Traceback", errors)

    def test_missing_input_file(self):
        """Отклонить путь к отсутствующему исходнику."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            args[1] = str(Path(directory) / "missing.json")
            self.assert_cli_error(args, "--input")

    def test_input_directory(self):
        """Отклонить папку вместо исходного файла."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            args[1] = directory
            self.assert_cli_error(args, "--input")

    def test_output_directory(self):
        """Отклонить папку вместо пути выходного файла."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            args[3] = directory
            self.assert_cli_error(args, "--output")

    def test_missing_output_parent(self):
        """Сообщить об отсутствии папки для бинарного результата."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            args[3] = str(Path(directory) / "missing/result.bin")
            self.assert_cli_error(args, "--output")

    def test_invalid_output_string(self):
        """Отклонить пустой путь и управляющие символы."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            for value in ("", " ", "bad\nfile.bin"):
                with self.subTest(value=value):
                    self.assert_cli_error(args[:3] + [value], "--output")

    def test_same_input_and_output(self):
        """Не разрешать использовать исходник как файл результата."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            args[3] = args[1]
            self.assert_cli_error(args, "--output")

    def test_hard_link_to_input(self):
        """Защитить исходник, если результат является его жёсткой ссылкой."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            original = Path(args[1]).read_bytes()
            os.link(args[1], args[3])
            self.assert_cli_error(args, "--output")
            self.assertEqual(Path(args[1]).read_bytes(), original)

    def test_required_options(self):
        """Проверить обязательность обоих путей CLI."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            self.assert_cli_error(args[2:], "--input")
            self.assert_cli_error(args[:2], "--output")

    def test_unknown_and_abbreviated_options(self):
        """Отклонить неизвестные и сокращённые названия параметров."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            for option in ("--unknown", "--test"):
                with self.subTest(option=option):
                    self.assert_cli_error(args + [option], option)

    def test_test_mode_is_a_flag(self):
        """Отклонить попытку передать переключателю значение false."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            self.assert_cli_error(args + ["--test-mode=false"], "--test-mode")

    def test_paths_with_spaces(self):
        """Принять корректные пути с пробелами."""
        with TemporaryDirectory(prefix="uvm stage 2 ") as directory:
            args = self.command_args(directory)
            settings = parse_args(args)
            self.assertEqual(settings.input, args[1])
            self.assertFalse(settings.test_mode)

    def test_read_failure(self):
        """Обработать отказ доступа между проверкой пути и чтением."""
        with TemporaryDirectory() as directory:
            args = self.command_args(directory)
            with patch("src.assembly_parser.Path.read_text",
                       side_effect=PermissionError):
                code, output, errors = self.invoke(args)
        self.assertEqual(code, DATA_ERROR)
        self.assertEqual(output, "")
        self.assertIn("прочитать исходный файл", errors)

    def test_help(self):
        """Показать справку со всеми тремя параметрами без исходника."""
        with redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as result:
                parse_args(["--help"])
        self.assertEqual(result.exception.code, SUCCESS)
        for option in ("--input", "--output", "--test-mode"):
            self.assertIn(option, output.getvalue())
