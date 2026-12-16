"""Тесты этапов 1–2: IR и байты должны совпадать с тестами спецификации УВМ."""
import contextlib
import io
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from assembler import AsmError, assemble, encode, encode_program, format_bytes, main
from interpreter import DATA_SIZE, VM, InterpreterError, bswap, decode, dump_xml, main

SPEC = """\
acc = 763
acc = mem[acc + 911]
mem[561] = acc
mem[acc + 58] = bswap(mem[27])
"""

EXPECTED_IR = [
    {"A": 2, "B": 763},
    {"A": 3, "B": 911},
    {"A": 1, "B": 561},
    {"A": 0, "B": 27, "C": 58},
]

EXPECTED_BYTES = [
    bytes.fromhex("DA1700"),
    bytes.fromhex("7B1C00"),
    bytes.fromhex("89110000"),
    bytes.fromhex("D800007400"),
]


class TestStage1(unittest.TestCase):
    def test_spec_ir(self):
        self.assertEqual(assemble(SPEC), EXPECTED_IR)

    def test_bases_comments_spaces(self):
        self.assertEqual(
            assemble("acc = 0x2FB  # 763\n\nmem [ 0b1000110001 ] = acc"),
            [{"A": 2, "B": 763}, {"A": 1, "B": 561}])

    def test_field_range(self):
        for src in ("acc = 32768", "mem[4194304] = acc",
                    "mem[acc + 32768] = bswap(mem[0])"):
            with self.assertRaises(AsmError):
                assemble(src)

    def test_bad_syntax(self):
        for src in ("acc = mem[911]", "mem[acc] = acc", "bswap(27)", "acc = -1"):
            with self.assertRaises(AsmError):
                assemble(src)


class TestStage2(unittest.TestCase):
    def test_spec_encoding(self):
        self.assertEqual([encode(i) for i in assemble(SPEC)], EXPECTED_BYTES)

    def test_spec_byte_output(self):
        self.assertEqual(
            format_bytes(assemble(SPEC)),
            "0xDA, 0x17, 0x00\n"
            "0x7B, 0x1C, 0x00\n"
            "0x89, 0x11, 0x00, 0x00\n"
            "0xD8, 0x00, 0x00, 0x74, 0x00")

    def test_program_length(self):
        self.assertEqual(len(encode_program(assemble(SPEC))), 15)  # 3+3+4+5

    def test_cli_writes_binary(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, "p.asm"), os.path.join(d, "p.bin")
            with open(src, "w", encoding="utf-8") as f:
                f.write(SPEC)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main([src, out, "--test"])
            self.assertEqual(rc, 0)
            self.assertIn("Ассемблировано команд: 4", buf.getvalue())
            with open(out, "rb") as f:
                self.assertEqual(f.read(), b"".join(EXPECTED_BYTES))

    def test_cli_error(self):
        with tempfile.TemporaryDirectory() as d:
            with contextlib.redirect_stderr(io.StringIO()):
                rc = main([os.path.join(d, "missing.asm"), os.path.join(d, "p.bin")])
            self.assertEqual(rc, 1)


class TestStage4(unittest.TestCase):
    def test_bswap_alu(self):
        self.assertEqual(bswap(0x11223344), 0x44332211)
        self.assertEqual(bswap(0x00001234), 0x34120000)
        self.assertEqual(bswap(0), 0)
        self.assertEqual(bswap(0xFFFFFFFF), 0xFFFFFFFF)
        self.assertEqual(bswap(bswap(0xDEADBEEF)), 0xDEADBEEF)

    def test_bswap_execute(self):
        vm = VM(encode_program(assemble(
            "acc = 0x1234\nmem[27] = acc\nacc = 0\nmem[acc + 58] = bswap(mem[27])\n")))
        vm.run()
        self.assertEqual(vm.data[58], 0x34120000)
        self.assertEqual(vm.data[27], 0x1234)  # источник не изменён
        self.assertEqual(vm.acc, 0)            # аккумулятор не меняется

    def test_bswap_program(self):
        src = (Path(__file__).parent / "examples" / "bswap.asm").read_text(encoding="utf-8")
        vm = VM(encode_program(assemble(src)))
        vm.run()
        self.assertEqual(vm.data[58], 873594880)
        self.assertEqual(vm.data[59], 4660)
        self.assertEqual(vm.executed, 5)

    def test_bswap_addr_error(self):
        vm = VM(b"")
        vm.acc = DATA_SIZE
        with self.assertRaises(InterpreterError):
            vm.execute({"A": 0, "B": 0, "C": 0})


if __name__ == "__main__":
    unittest.main()