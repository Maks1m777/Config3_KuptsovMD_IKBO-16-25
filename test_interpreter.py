"""Тесты этапа 3: декодирование, выполнение, копирование массива, XML-дамп."""
import contextlib
import io
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from assembler import assemble, encode, encode_program
from interpreter import DATA_SIZE, VM, InterpreterError, decode, dump_xml, main, bswap

COPY_ASM = (Path(__file__).parent / "examples" / "copy.asm").read_text(encoding="utf-8")
VALUES = [11, 22, 33, 44, 55]


class TestStage3(unittest.TestCase):
    def test_decode_roundtrip(self):
        for ir in ({"A": 2, "B": 763}, {"A": 3, "B": 911},
                   {"A": 1, "B": 561}, {"A": 0, "B": 27, "C": 58}):
            self.assertEqual(decode(encode(ir), 0)[0], ir)

    def test_load_write_read(self):
        vm = VM(encode_program(assemble(
            "acc = 763\nmem[561] = acc\nacc = 561\nacc = mem[acc + 0]\n")))
        vm.run()
        self.assertEqual(vm.acc, 763)
        self.assertEqual(vm.data[561], 763)

    def test_copy_array(self):
        code = encode_program(assemble(COPY_ASM))
        vm = VM(code)
        vm.run()
        self.assertEqual(list(vm.data[200:205]), VALUES)
        self.assertEqual(list(vm.data[100:105]), VALUES)  # источник не изменён
        self.assertEqual(vm.code, code)                   # память команд отделена
        self.assertEqual(vm.executed, 25)

    def test_xml_dump(self):
        vm = VM(encode_program(assemble(COPY_ASM)))
        vm.run()
        root = ET.fromstring(dump_xml(vm, 200, 204))
        self.assertEqual(root.tag, "memory")
        self.assertEqual([(c.get("address"), c.text) for c in root],
                         [(str(200 + i), str(v)) for i, v in enumerate(VALUES)])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            bin_path, xml_path = os.path.join(d, "p.bin"), os.path.join(d, "d.xml")
            with open(bin_path, "wb") as f:
                f.write(encode_program(assemble(COPY_ASM)))
            with contextlib.redirect_stdout(io.StringIO()):
                rc = main([bin_path, xml_path, "200", "204"])
            self.assertEqual(rc, 0)
            root = ET.parse(xml_path).getroot()
            self.assertEqual([c.text for c in root], list(map(str, VALUES)))

    def test_errors(self):
        with self.assertRaises(InterpreterError):
            VM(b"\xDA\x17").run()         # обрыв команды
        with self.assertRaises(InterpreterError):
            VM(b"\x04\x00\x00").run()     # неизвестный opcode
        vm = VM(b"")
        vm.acc = DATA_SIZE
        with self.assertRaises(InterpreterError):
            vm.execute({"A": 3, "B": 0})  # адрес вне памяти данных

class TestStage5(unittest.TestCase):
    TASKS = [
        ("task.asm", 100, [4660, 255, 32767, 1, 11068],
         [873594880, 4278190080, 4286513152, 16777216, 1009451008]),
        ("task2.asm", 200, [0, 256, 2748, 17185, 32767],
         [0, 65536, 3154771968, 558039040, 4286513152]),
        ("task3.asm", 300, [2, 4096, 8191, 16384, 32767],
         [33554432, 1048576, 4280221696, 4194304, 4286513152]),
    ]

    def test_task_inplace(self):
        for name, base, before, after in self.TASKS:
            src = (Path(__file__).parent / "examples" / name).read_text(encoding="utf-8")
            vm = VM(encode_program(assemble(src)))
            vm.run()
            self.assertEqual(list(vm.data[base:base + 5]), after)  # результат в исходном векторе
            self.assertEqual([bswap(x) for x in after], before)    # bswap — инволюция

if __name__ == "__main__":
    unittest.main()
