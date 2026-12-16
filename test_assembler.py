"""Тесты этапа 1: IR должен совпадать с полями из тестов спецификации УВМ."""
import unittest

from assembler import AsmError, assemble, format_ir

SPEC = """\
acc = 763
acc = mem[acc + 911]
mem[561] = acc
mem[acc + 58] = bswap(mem[27])
"""

EXPECTED = [
    {"A": 2, "B": 763},
    {"A": 3, "B": 911},
    {"A": 1, "B": 561},
    {"A": 0, "B": 27, "C": 58},
]


class TestStage1(unittest.TestCase):
    def test_spec_ir(self):
        self.assertEqual(assemble(SPEC), EXPECTED)

    def test_spec_output(self):
        self.assertEqual(
            format_ir(assemble(SPEC)),
            "(A=2, B=763)\n(A=3, B=911)\n(A=1, B=561)\n(A=0, B=27, C=58)")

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


if __name__ == "__main__":
    unittest.main()