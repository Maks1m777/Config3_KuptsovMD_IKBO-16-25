#!/usr/bin/env python3
"""Ассемблер УВМ. Этапы 1–2: текст -> IR -> машинный код."""

import argparse
import re
import sys

NUM = r"(?:0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+|[0-9]+)"

OPCODES = {"load": 2, "read": 3, "write": 1, "bswap": 0}

PATTERNS = [
    ("load",  re.compile(rf"^acc\s*=\s*({NUM})$")),
    ("read",  re.compile(rf"^acc\s*=\s*mem\s*\[\s*acc\s*\+\s*({NUM})\s*\]$")),
    ("write", re.compile(rf"^mem\s*\[\s*({NUM})\s*\]\s*=\s*acc$")),
    ("bswap", re.compile(
        rf"^mem\s*\[\s*acc\s*\+\s*({NUM})\s*\]\s*=\s*"
        rf"bswap\s*\(\s*mem\s*\[\s*({NUM})\s*\]\s*\)$")),
]

FIELD_ORDER = {"load": ("B",), "read": ("B",), "write": ("B",), "bswap": ("C", "B")}

FIELD_MAX = {
    ("load", "B"): (1 << 15) - 1,   # биты 3–17
    ("read", "B"): (1 << 15) - 1,
    ("write", "B"): (1 << 22) - 1,  # биты 3–24
    ("bswap", "B"): (1 << 22) - 1,
    ("bswap", "C"): (1 << 15) - 1,  # биты 25–39
}

# Размер команды в байтах по opcode (поле A)
SIZES = {2: 3, 3: 3, 1: 4, 0: 5}


class AsmError(Exception):
    """Ошибка синтаксиса или диапазона поля."""


def parse_number(text: str) -> int:
    return int(text, 0) if text[:2].lower() in ("0x", "0b", "0o") else int(text, 10)


def parse_line(line: str, lineno: int) -> dict:
    for op, pattern in PATTERNS:
        m = pattern.match(line)
        if not m:
            continue
        values = dict(zip(FIELD_ORDER[op], map(parse_number, m.groups())))
        instr = {"A": OPCODES[op]}
        for field in ("B", "C"):
            if field not in values:
                continue
            value = values[field]
            limit = FIELD_MAX[(op, field)]
            if not 0 <= value <= limit:
                raise AsmError(
                    f"строка {lineno}: поле {field}={value} вне диапазона 0..{limit}")
            instr[field] = value
        return instr
    raise AsmError(f"строка {lineno}: нераспознанная команда: {line!r}")


def assemble(text: str) -> list:
    """Текст программы -> IR: список словарей с полями A, B[, C]."""
    program = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if line:
            program.append(parse_line(line, lineno))
    return program


def encode(instr: dict) -> bytes:
    """IR-команда -> байты: A | B<<3 | C<<25, little-endian."""
    value = instr["A"] | (instr["B"] << 3) | (instr.get("C", 0) << 25)
    return value.to_bytes(SIZES[instr["A"]], "little")


def encode_program(program: list) -> bytes:
    return b"".join(map(encode, program))


def format_bytes(program: list) -> str:
    """Байтовый формат, как в тестах спецификации УВМ."""
    return "\n".join(", ".join(f"0x{b:02X}" for b in encode(i)) for i in program)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Ассемблер УВМ (этапы 1–2)")
    p.add_argument("source", help="путь к исходному файлу с текстом программы")
    p.add_argument("output", help="путь к двоичному файлу результата")
    p.add_argument("-t", "--test", action="store_true",
                   help="режим тестирования: вывести байты команд на экран")
    args = p.parse_args(argv)

    try:
        with open(args.source, encoding="utf-8") as f:
            program = assemble(f.read())
        with open(args.output, "wb") as f:
            f.write(encode_program(program))
    except (OSError, AsmError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1

    if args.test and program:
        print(format_bytes(program))
    print(f"Ассемблировано команд: {len(program)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())