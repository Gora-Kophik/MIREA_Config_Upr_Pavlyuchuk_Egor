"""Модульные тесты для проверки ассемблера и интерпретатора УВМ."""

import os
import sys
import unittest

SRC_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "src")
)
sys.path.insert(0, SRC_DIR)

import assembler
import interpreter

ZERO_VAL = 0
ONE_VAL = 1
BYTE_COUNT_44 = 44

OP_NOT_EQUAL = 4
OP_LOAD_CONST = 5
OP_READ_MEM = 10
OP_WRITE_MEM = 14

SPEC_B1 = 195
SPEC_C1 = 448
SPEC_B2 = 91
SPEC_C2 = 471
SPEC_D2 = 729
SPEC_B3 = 431
SPEC_C3 = 343
SPEC_B4 = 700
SPEC_C4 = 939
SPEC_D4 = 940

SPEC_EXPECTED_BYTES = bytes(
    [
        0x35, 0x0C, 0x00, 0x00, 0xC0, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00,
        0xBA, 0x75, 0x1D, 0x00, 0x00, 0xD9, 0x02, 0x00, 0x00, 0x00, 0x00,
        0xFE, 0x1A, 0x00, 0x00, 0x57, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00,
        0xC4, 0x2B, 0x00, 0x00, 0xAB, 0x03, 0x00, 0xC0, 0x3A, 0x00, 0x00,
    ]
)

ADDR_10 = 10
ADDR_11 = 11
ADDR_12 = 12
ADDR_20 = 20
ADDR_21 = 21

VAL_50 = 50
VAL_100 = 100
VAL_121 = 121
VAL_200 = 200
VEC_LEN = 8
VEC_INPUT = [121, 50, 121, 0, 999, 121, 120, 122]
VEC_EXPECTED = [0, 1, 0, 1, 1, 0, 1, 1]

def execute_raw_program(raw_cmds):
    """Ассемблирует и запускает список команд, возвращая память данных."""
    ir_prog = assembler.translate_to_ir(raw_cmds)
    machine_code = assembler.translate_to_machine_code(ir_prog)
    step = interpreter.COMMAND_SIZE
    inst_mem = [
        machine_code[idx : idx + step]
        for idx in range(ZERO_VAL, len(machine_code), step)
    ]
    data_mem = [ZERO_VAL] * interpreter.DATA_MEMORY_SIZE
    interpreter.run_interpreter(inst_mem, data_mem)
    return data_mem

class TestUvmSpecification(unittest.TestCase):
    """Набор модульных тестов по спецификации УВМ (Вариант 18)."""

    def test_spec_machine_code_bytes(self):
        """Проверяет побайтовое совпадение с 4 тестами из спецификации."""
        ir_prog = [
            {"A": OP_LOAD_CONST, "B": SPEC_B1, "C": SPEC_C1},
            {"A": OP_READ_MEM, "B": SPEC_B2, "C": SPEC_C2, "D": SPEC_D2},
            {"A": OP_WRITE_MEM, "B": SPEC_B3, "C": SPEC_C3},
            {"A": OP_NOT_EQUAL, "B": SPEC_B4, "C": SPEC_C4, "D": SPEC_D4},
        ]
        result = assembler.translate_to_machine_code(ir_prog)
        self.assertEqual(len(result), BYTE_COUNT_44)
        self.assertEqual(result, SPEC_EXPECTED_BYTES)

    def test_memory_read_and_write(self):
        """Проверяет команды load_const, read_mem и write_mem."""
        raw_cmds = [
            {"cmd": "load_const", "B": ADDR_10, "C": VAL_100},
            {"cmd": "load_const", "B": ZERO_VAL, "C": ADDR_10},
            {"cmd": "read_mem", "B": ZERO_VAL, "C": ZERO_VAL, "D": ONE_VAL},
            {"cmd": "load_const", "B": ADDR_11, "C": ADDR_20},
            {"cmd": "write_mem", "B": ONE_VAL, "C": ADDR_11},
        ]
        data_mem = execute_raw_program(raw_cmds)
        self.assertEqual(data_mem[ADDR_20], VAL_100)

    def test_alu_not_equal(self):
        """Проверяет бинарную операцию '!=' для равных и разных чисел."""
        raw_cmds = [
            {"cmd": "load_const", "B": ZERO_VAL, "C": VAL_121},
            {"cmd": "load_const", "B": ADDR_10, "C": VAL_121},
            {"cmd": "load_const", "B": ADDR_11, "C": VAL_200},
            {"cmd": "not_equal", "B": ADDR_20, "C": ADDR_10, "D": ZERO_VAL},
            {"cmd": "not_equal", "B": ADDR_21, "C": ADDR_11, "D": ZERO_VAL},
        ]
        data_mem = execute_raw_program(raw_cmds)
        self.assertEqual(data_mem[ADDR_20], ZERO_VAL)
        self.assertEqual(data_mem[ADDR_21], ONE_VAL)

    def test_vector_not_equal_121(self):
        """Проверяет итоговую задачу: вектор длины 8 != 121 на месте."""
        raw_cmds = [{"cmd": "load_const", "B": ZERO_VAL, "C": VAL_121}]
        for idx in range(VEC_LEN):
            addr = ADDR_10 + idx
            raw_cmds.append(
                {"cmd": "load_const", "B": addr, "C": VEC_INPUT[idx]}
            )
        for idx in range(VEC_LEN):
            addr = ADDR_10 + idx
            raw_cmds.append(
                {"cmd": "not_equal", "B": addr, "C": addr, "D": ZERO_VAL}
            )
        data_mem = execute_raw_program(raw_cmds)
        actual_vec = data_mem[ADDR_10 : ADDR_10 + VEC_LEN]
        self.assertEqual(actual_vec, VEC_EXPECTED)

if __name__ == "__main__":
    unittest.main()
