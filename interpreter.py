#!/usr/bin/env python3
"""Интерпретатор УВМ. Этапы 3–4: цикл интерпретации, память, базовые команды, ALU."""

import argparse
import sys
import xml.etree.ElementTree as ET
from array import array

from assembler import SIZES

DATA_SIZE = 1 << 22        # адресное пространство данных (поле B, биты 3–24)
WORD_MASK = 0xFFFFFFFF     # разрядность ячейки данных — 32 бита

def bswap(value: int) -> int:
    """ALU: перестановка байтов 32-битного слова (0x11223344 -> 0x44332211)."""
    return int.from_bytes(value.to_bytes(4, "little"), "big")

class InterpreterError(Exception):
    """Ошибка выполнения программы УВМ."""


def decode(code: bytes, pc: int) -> tuple:
    """Байты команды -> IR (словарь A, B[, C]) и следующий pc."""
    if pc >= len(code):
        raise InterpreterError(f"pc={pc}: выход за пределы памяти команд")
    a = code[pc] & 0b111
    if a not in SIZES:
        raise InterpreterError(f"pc={pc}: неизвестный opcode A={a}")
    size = SIZES[a]
    if pc + size > len(code):
        raise InterpreterError(f"pc={pc}: обрыв команды (нужно {size} байт)")
    value = int.from_bytes(code[pc:pc + size], "little")
    b_mask = (1 << 15) - 1 if a in (2, 3) else (1 << 22) - 1
    instr = {"A": a, "B": (value >> 3) & b_mask}
    if a == 0:
        instr["C"] = (value >> 25) & 0x7FFF
    return instr, pc + size


class VM:
    """Модель УВМ: раздельные память команд и память данных."""

    def __init__(self, code: bytes):
        self.code = code                         # память команд (байты)
        self.data = array("I", [0]) * DATA_SIZE  # память данных (32-битные ячейки)
        self.acc = 0
        self.pc = 0
        self.executed = 0

    def check_addr(self, addr: int):
        if not 0 <= addr < DATA_SIZE:
            raise InterpreterError(f"адрес {addr} вне памяти данных 0..{DATA_SIZE - 1}")

    def execute(self, instr: dict):
        a = instr["A"]
        if a == 2:                    # загрузка константы
            self.acc = instr["B"]
        elif a == 3:                  # чтение: acc = mem[acc + B]
            addr = self.acc + instr["B"]
            self.check_addr(addr)
            self.acc = self.data[addr]
        elif a == 1:                  # запись: mem[B] = acc
            self.data[instr["B"]] = self.acc & WORD_MASK
        elif a == 0:                  # bswap: mem[acc + C] = bswap(mem[B])
            addr = self.acc + instr["C"]
            self.check_addr(addr)
            self.data[addr] = bswap(self.data[instr["B"]])
        else:
            raise InterpreterError(f"неизвестный opcode A={a}")

    def run(self):
        while self.pc < len(self.code):
            instr, self.pc = decode(self.code, self.pc)
            self.execute(instr)
            self.executed += 1


def dump_xml(vm: VM, start: int, end: int) -> str:
    """Дамп памяти данных в формате XML (диапазон включительно)."""
    root = ET.Element("memory", start=str(start), end=str(end))
    for addr in range(start, end + 1):
        ET.SubElement(root, "cell", address=str(addr)).text = str(vm.data[addr])
    ET.indent(root, space="  ")
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            + ET.tostring(root, encoding="unicode") + "\n")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Интерпретатор УВМ (этап 3)")
    p.add_argument("binary", help="путь к бинарному файлу с ассемблированной программой")
    p.add_argument("dump", help="путь к файлу XML-дампа памяти после выполнения")
    p.add_argument("start", type=int, help="начальный адрес дампа (включительно)")
    p.add_argument("end", type=int, help="конечный адрес дампа (включительно)")
    args = p.parse_args(argv)

    try:
        if not 0 <= args.start <= args.end < DATA_SIZE:
            raise InterpreterError(
                f"диапазон {args.start}..{args.end} вне памяти 0..{DATA_SIZE - 1}")
        with open(args.binary, "rb") as f:
            vm = VM(f.read())
        vm.run()
        with open(args.dump, "w", encoding="utf-8") as f:
            f.write(dump_xml(vm, args.start, args.end))
    except (OSError, InterpreterError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1

    print(f"Выполнено команд: {vm.executed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())