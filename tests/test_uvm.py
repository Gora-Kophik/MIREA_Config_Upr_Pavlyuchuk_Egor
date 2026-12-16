"""Модульные тесты для ассемблера и интерпретатора УВМ."""

import os
import sys
import unittest

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..", "src"))
)

from src import assembler, interpreter

ZERO_VAL = 0
ONE_VAL = 1
BYTE_COUNT_44 = 44
ADDR_10 = 10
ADDR_11 = 11
ADDR_12 = 12
ADDR_20 = 20
ADDR_21 = 21
VAL_100 = 100
VAL_121 = 121
VAL_200 = 200


class TestAssemblerAndInterpreter(unittest.TestCase):
    """Набор тестов для проверки кодирования и исполнения команд УВМ."""

    def test_spec_bytes_encoding(self):
        """Проверяет точное совпадение байтов с тестами из спецификации."""
        ir_prog = [
            {"A": 5, "B": 195, "C": 448},
            {"A": 10, "B": 91, "C": 471, "D": 729},
            {"A": 14, "B": 431, "C": 343},
            {"A": 4, "B": 700, "C": 939, "D": 940},
        ]
        expected = bytes(
            [
                0x35, 0x0C, 0x00, 0x00, 0xC0, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00,
                0xBA, 0x75, 0x1D, 0x00, 0x00, 0xD9, 0x02, 0x00, 0x00, 0x00, 0x00,
                0xFE, 0x1A, 0x00, 0x00, 0x57, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00,
                0xC4, 0x2B, 0x00, 0x00, 0xAB, 0x03, 0x00, 0xC0, 0x3A, 0x00, 0x00,
            ]
        )
        result = assembler.translate_to_machine_code(ir_prog)
        self.assertEqual(len(result), BYTE_COUNT_44)
        self.assertEqual(result, expected)

    def test_memory_copy_operations(self):
        """Проверяет работу команд load_const, read_mem и write_mem."""
        raw_cmds = [
            {"cmd": "load_const", "B": ADDR_10, "C": VAL_100},
            {"cmd": "load_const", "B": ZERO_VAL, "C": ADDR_10},
            {"cmd": "read_mem", "B": ZERO_VAL, "C": ZERO_VAL, "D": ONE_VAL},
            {"cmd": "load_const", "B": ADDR_11, "C": ADDR_20},
            {"cmd": "write_mem", "B": ONE_VAL, "C": ADDR_11},
        ]
        machine_code = assembler.translate_to_machine_code(
            assembler.translate_to_ir(raw_cmds)
        )
        inst_mem = [
            machine_code[idx : idx + interpreter.COMMAND_SIZE]
            for idx in range(
                ZERO_VAL, len(machine_code), interpreter.COMMAND_SIZE
            )
        ]
        data_mem = [ZERO_VAL] * interpreter.DATA_MEMORY_SIZE
        interpreter.run_interpreter(inst_mem, data_mem)
        self.assertEqual(data_mem[ADDR_20], VAL_100)

    def test_not_equal_alu_operation(self):
        """Проверяет выполнение бинарной операции '!=' в АЛУ."""
        raw_cmds = [
            {"cmd": "load_const", "B": ZERO_VAL, "C": VAL_121},
            {"cmd": "load_const", "B": ADDR_10, "C": VAL_121},
            {"cmd": "load_const", "B": ADDR_11, "C": VAL_200},
            {"cmd": "not_equal", "B": ADDR_20, "C": ADDR_10, "D": ZERO_VAL},
            {"cmd": "not_equal", "B": ADDR_21, "C": ADDR_11, "D": ZERO_VAL},
        ]
        machine_code = assembler.translate_to_machine_code(
            assembler.translate_to_ir(raw_cmds)
        )
        inst_mem = [
            machine_code[idx : idx + interpreter.COMMAND_SIZE]
            for idx in range(
                ZERO_VAL, len(machine_code), interpreter.COMMAND_SIZE
            )
        ]
        data_mem = [ZERO_VAL] * interpreter.DATA_MEMORY_SIZE
        interpreter.run_interpreter(inst_mem, data_mem)
        self.assertEqual(data_mem[ADDR_20], ZERO_VAL)
        self.assertEqual(data_mem[ADDR_21], ONE_VAL)


if __name__ == "__main__":
    unittest.main()
