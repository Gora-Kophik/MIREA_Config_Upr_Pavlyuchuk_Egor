"""Модуль ассемблера для учебной виртуальной машины."""

import argparse
import sys
import yaml

CMD_SIZE_BYTES = 11
MIN_FIELD_VAL = 0
FIRST_LINE_NUM = 1
EXIT_ERR_CODE = 1

OP_NOT_EQUAL = 4
OP_LOAD_CONST = 5
OP_READ_MEM = 10
OP_WRITE_MEM = 14

OFF_B = 4
OFF_C_READ = 12
OFF_C_STD = 32
OFF_D_READ = 40
OFF_D_ALU = 60

BITS_8 = 8
BITS_20 = 20
BITS_28 = 28

COMMANDS_SPEC = {
    "load_const": {
        "opcode": OP_LOAD_CONST,
        "layout": [("B", OFF_B, BITS_28), ("C", OFF_C_STD, BITS_20)],
    },
    "read_mem": {
        "opcode": OP_READ_MEM,
        "layout": [
            ("B", OFF_B, BITS_8),
            ("C", OFF_C_READ, BITS_28),
            ("D", OFF_D_READ, BITS_28),
        ],
    },
    "write_mem": {
        "opcode": OP_WRITE_MEM,
        "layout": [("B", OFF_B, BITS_28), ("C", OFF_C_STD, BITS_28)],
    },
    "not_equal": {
        "opcode": OP_NOT_EQUAL,
        "layout": [
            ("B", OFF_B, BITS_28),
            ("C", OFF_C_STD, BITS_28),
            ("D", OFF_D_ALU, BITS_28),
        ],
    },
}

OPCODE_TO_NAME = {
    spec["opcode"]: name for name, spec in COMMANDS_SPEC.items()
}


def parse_arguments():
    """Разбирает аргументы командной строки при запуске программы."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ")
    parser.add_argument("-i", "--input", required=True, help="Входной YAML")
    parser.add_argument("-o", "--output", required=True, help="Выходной BIN")
    parser.add_argument(
        "-t", "--test", action="store_true", help="Режим тестирования"
    )
    return parser.parse_args()


def load_yaml_program(file_path):
    """Читает исходный YAML-файл и возвращает список команд программы."""
    try:
        with open(file_path, "r", encoding="utf-8") as file_obj:
            data = yaml.safe_load(file_obj)
    except (FileNotFoundError, yaml.YAMLError) as err:
        print(f"Ошибка чтения файла: {err}")
        sys.exit(EXIT_ERR_CODE)
    if not isinstance(data, dict) or "program" not in data:
        print("Ошибка: отсутствует корневой список 'program'.")
        sys.exit(EXIT_ERR_CODE)
    return data["program"]


def parse_single_command(index, item):
    """Проверяет одну команду из YAML и переводит её в словарь полей."""
    if not isinstance(item, dict) or "cmd" not in item:
        print(f"Ошибка в команде №{index}: не указано поле 'cmd'.")
        sys.exit(EXIT_ERR_CODE)
    cmd_name = item["cmd"]
    if cmd_name not in COMMANDS_SPEC:
        print(f"Ошибка в команде №{index}: неизвестная команда '{cmd_name}'.")
        sys.exit(EXIT_ERR_CODE)
    spec = COMMANDS_SPEC[cmd_name]
    ir_cmd = {"A": spec["opcode"]}
    for field, _, bit_width in spec["layout"]:
        if field not in item:
            print(f"Ошибка в команде №{index}: нет поля '{field}'.")
            sys.exit(EXIT_ERR_CODE)
        val = int(item[field])
        max_val = (FIRST_LINE_NUM << bit_width) - FIRST_LINE_NUM
        if val < MIN_FIELD_VAL or val > max_val:
            print(f"Ошибка в команде №{index}: переполнение поля '{field}'.")
            sys.exit(EXIT_ERR_CODE)
        ir_cmd[field] = val
    return ir_cmd


def translate_to_ir(raw_commands):
    """Переводит весь список команд во внутреннее представление."""
    return [
        parse_single_command(idx, item)
        for idx, item in enumerate(raw_commands, start=FIRST_LINE_NUM)
    ]


def encode_command(ir_cmd):
    """Упаковывает одну команду в 11 байт в формате little-endian."""
    cmd_name = OPCODE_TO_NAME[ir_cmd["A"]]
    packed = ir_cmd["A"]
    for field, bit_offset, _ in COMMANDS_SPEC[cmd_name]["layout"]:
        packed |= ir_cmd[field] << bit_offset
    return packed.to_bytes(CMD_SIZE_BYTES, byteorder="little")


def translate_to_machine_code(ir_program):
    """Собирает машинный код всей программы в единую байтовую строку."""
    code = bytearray()
    for ir_cmd in ir_program:
        code.extend(encode_command(ir_cmd))
    return bytes(code)


def print_test_bytes(machine_code):
    """Печатает машинный код по командам в шестнадцатеричном формате."""
    for idx in range(MIN_FIELD_VAL, len(machine_code), CMD_SIZE_BYTES):
        chunk = machine_code[idx : idx + CMD_SIZE_BYTES]
        print(", ".join(f"0x{byte:02X}" for byte in chunk))


def main():
    """Главная точка входа: связывает чтение, трансляцию и запись файла."""
    args = parse_arguments()
    raw_program = load_yaml_program(args.input)
    ir_program = translate_to_ir(raw_program)
    machine_code = translate_to_machine_code(ir_program)
    with open(args.output, "wb") as out_file:
        out_file.write(machine_code)
    print(f"Размер выходного файла: {len(machine_code)} байт")
    if args.test:
        print_test_bytes(machine_code)


if __name__ == "__main__":
    main()
