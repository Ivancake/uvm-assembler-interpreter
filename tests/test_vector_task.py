"""Проверки задачи этапа 5: семь элементов вектора в степени 109."""

from contextlib import redirect_stdout
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from src.assembly_parser import load_program
from src.instructions import POW_OPCODE, READ_MEM_OPCODE, WRITE_MEM_OPCODE
from src.interpreter import main as interpret_main
from src.machine_code import encode_program
from src.main import SUCCESS, main as assemble_main
from src.virtual_machine import VirtualMachine


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
VECTOR_START = 200
VECTOR_LENGTH = 7
VECTOR_END = VECTOR_START + VECTOR_LENGTH - 1
EXPONENT_ADDRESS = 207
EXPONENT = 109
CASES = (
    ("vector_1.json", [0, 1, 2, 3, 4, 5, 6]),
    ("vector_2.json", [2, 3, 5, 7, 11, 13, 17]),
    ("vector_3.json", [6, 2, 6, 0, 1, 2, 5])
)


def expected_power(value):
    """Вычислить эталон повторным умножением, независимо от реализации pow."""
    result = 1
    for _ in range(EXPONENT):
        result *= value
    return result


class TestVectorTask(unittest.TestCase):
    """Проверить три самостоятельные программы и их итоговые XML-дампы."""

    def test_three_vectors_in_place(self):
        """Сравнить семь ячеек с эталоном после исполнения каждого примера."""
        for filename, vector in CASES:
            with self.subTest(filename=filename):
                instructions = load_program(EXAMPLES / filename)
                program = b"".join(encode_program(instructions))
                self.assertEqual(len(program), 192)
                self.assertLessEqual(len(program), VECTOR_START)
                machine = VirtualMachine(program)
                memory = machine.run()
                actual = [memory.read(VECTOR_START + i)
                          for i in range(VECTOR_LENGTH)]
                self.assertEqual(actual, [expected_power(v) for v in vector])
                self.assertEqual(memory.read(EXPONENT_ADDRESS), EXPONENT)
                self.assertEqual(machine.pc, 192)
                self.assertEqual(machine.steps, 44)
                self.assertEqual(machine.accumulator, actual[-1])
                self.assertEqual([memory.read(i) for i in range(len(program))],
                                 list(program))

    def test_seven_pow_operations(self):
        """Использовать один показатель 109 и записывать результаты в вектор."""
        for filename, _ in CASES:
            with self.subTest(filename=filename):
                program = load_program(EXAMPLES / filename)
                powers = [i for i in program if i.a == POW_OPCODE]
                reads = [i for i in program if i.a == READ_MEM_OPCODE]
                writes = [i.b for i in program if i.a == WRITE_MEM_OPCODE]
                self.assertEqual(len(powers), VECTOR_LENGTH)
                self.assertEqual(len(reads), VECTOR_LENGTH)
                self.assertEqual([i.b for i in powers],
                                 [EXPONENT_ADDRESS] * VECTOR_LENGTH)
                self.assertEqual(writes[-VECTOR_LENGTH:],
                                 list(range(VECTOR_START, VECTOR_END + 1)))

    def test_three_cli_xml_dumps(self):
        """Собрать и исполнить все примеры через оба CLI и сверить весь XML."""
        for filename, vector in CASES:
            with self.subTest(filename=filename):
                with TemporaryDirectory() as directory:
                    binary = Path(directory) / "vector.bin"
                    dump = Path(directory) / "vector.xml"
                    with redirect_stdout(io.StringIO()):
                        assembled = assemble_main([
                            "--input", str(EXAMPLES / filename),
                            "--output", str(binary)
                        ])
                        executed = interpret_main([
                            "--input", str(binary), "--output", str(dump),
                            "--start", str(VECTOR_START),
                            "--end", str(VECTOR_END)
                        ])
                    self.assertEqual(assembled, SUCCESS)
                    self.assertEqual(executed, SUCCESS)
                    root = ET.parse(dump).getroot()
                    self.assertEqual(root.tag, "memory")
                    self.assertEqual(root.attrib,
                                     {"start": "200", "end": "206"})
                    self.assertEqual([int(c.attrib["address"]) for c in root],
                                     list(range(VECTOR_START, VECTOR_END + 1)))
                    self.assertEqual([int(c.text) for c in root],
                                     [expected_power(v) for v in vector])

    def test_known_result_for_two(self):
        """Сверить 2¹⁰⁹ с явно заданным целочисленным результатом."""
        program = b"".join(encode_program(load_program(
            EXAMPLES / "vector_1.json"
        )))
        memory = VirtualMachine(program).run()
        self.assertEqual(memory.read(202),
                         649037107316853453566312041152512)
