"""Проверки вычислений pow и сохранения целочисленных результатов УВМ."""

from contextlib import redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from src.assembly_parser import load_program
from src.instructions import Instruction
from src.interpreter import main as interpret_main
from src.machine_code import encode_program
from src.main import SUCCESS, main as assemble_main
from src.memory_dump import write_dump
from src.virtual_machine import VirtualMachine


EXAMPLE = Path(__file__).resolve().parents[1] / "examples/pow.json"


def machine_for(instructions):
    """Создать УВМ из реально закодированных команд для проверки вычислений."""
    return VirtualMachine(b"".join(encode_program(instructions)))


class TestPow(unittest.TestCase):
    """Проверить порядок операндов, особые значения и запись результата."""

    def test_example_program(self):
        """Исполнить весь JSON-пример: записать 3 в память и вычислить 2³."""
        machine = machine_for(load_program(EXAMPLE))
        memory = machine.run()
        self.assertEqual(memory.read(200), 3)
        self.assertEqual(memory.read(201), 8)
        self.assertEqual(machine.accumulator, 8)
        self.assertEqual(machine.pc, 25)
        self.assertEqual(machine.steps, 5)

    def test_known_powers(self):
        """Проверить порядок операндов, нулевое основание и степени 0 и 1."""
        cases = (
            (3, 2, 9), (0, 5, 0), (7, 0, 1),
            (0, 0, 1), (7, 1, 7), (2, 10, 1024)
        )
        for base, exponent, expected in cases:
            with self.subTest(base=base, exponent=exponent):
                machine = machine_for([
                    Instruction(31, base), Instruction(8, 200),
                    Instruction(11, 201)
                ])
                machine.memory.write(200, exponent)
                machine.run()
                self.assertEqual(machine.accumulator, expected)
                self.assertEqual(machine.memory.read(201), expected)
                self.assertEqual(machine.memory.read(200), exponent)

    def test_base_read_from_memory(self):
        """Использовать значение, прочитанное в аккумулятор из памяти."""
        machine = machine_for([
            Instruction(31, 202), Instruction(5),
            Instruction(8, 200), Instruction(11, 201)
        ])
        machine.memory.write(202, 3)
        machine.memory.write(200, 4)
        machine.run()
        self.assertEqual(machine.memory.read(201), 81)
        self.assertEqual(machine.memory.read(202), 3)

    def test_consecutive_powers(self):
        """Передать результат первой степени в следующую команду pow."""
        machine = machine_for([
            Instruction(31, 2), Instruction(8, 200),
            Instruction(8, 201), Instruction(11, 202)
        ])
        machine.memory.write(200, 3)
        machine.memory.write(201, 2)
        machine.run()
        self.assertEqual(machine.accumulator, 64)
        self.assertEqual(machine.memory.read(202), 64)

    def test_exponent_from_code_cell(self):
        """Прочитать показатель степени из общей ячейки машинного кода."""
        machine = machine_for([
            Instruction(5), Instruction(8, 0), Instruction(11, 200)
        ])
        machine.run()
        self.assertEqual(machine.memory.read(0), 5)
        self.assertEqual(machine.memory.read(200), 3125)

    def test_large_integer_in_xml(self):
        """Не усекать результат 2¹⁰⁰ при записи в память и сериализации XML."""
        expected = 1267650600228229401496703205376
        machine = machine_for([
            Instruction(31, 2), Instruction(8, 200), Instruction(11, 201)
        ])
        machine.memory.write(200, 100)
        memory = machine.run()
        self.assertEqual(memory.read(201), expected)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "pow.xml"
            write_dump(path, memory, 201, 201)
            self.assertEqual(ET.parse(path).getroot()[0].text, str(expected))

    def test_full_cli_pipeline(self):
        """Собрать JSON-пример и проверить результат pow в реальном XML."""
        with TemporaryDirectory() as directory:
            binary = Path(directory) / "pow.bin"
            dump = Path(directory) / "pow.xml"
            with redirect_stdout(io.StringIO()):
                assembled = assemble_main([
                    "--input", str(EXAMPLE), "--output", str(binary)
                ])
                executed = interpret_main([
                    "--input", str(binary), "--output", str(dump),
                    "--start", "200", "--end", "201"
                ])
            self.assertEqual(assembled, SUCCESS)
            self.assertEqual(executed, SUCCESS)
            self.assertEqual(binary.stat().st_size, 25)
            cells = list(ET.parse(dump).getroot())
            self.assertEqual([int(cell.text) for cell in cells], [3, 8])

    def test_unknown_execute_opcode(self):
        """Не трактовать неизвестную команду как арифметическую операцию."""
        with self.assertRaisesRegex(ValueError, "Неизвестный код"):
            VirtualMachine(b"").execute(Instruction(0))
