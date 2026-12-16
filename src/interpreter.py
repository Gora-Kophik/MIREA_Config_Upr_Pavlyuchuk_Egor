"""Модуль интерпретатора для учебной виртуальной машины."""

import argparse
import csv
import sys

COMMAND_SIZE = 11
DATA_MEMORY_SIZE = 2048
EXIT_ERR_CODE = 1
ZERO_VAL = 0
ONE_VAL = 1
RANGE_PARTS_COUNT = 2

OP_NOT_EQUAL = 4
OP_LOAD_CONST = 5
OP_READ_MEM = 10
OP_WRITE_MEM = 14

OFF_A = 0
OFF_B = 4
OFF_C_READ = 12
OFF_C_STD = 32
OFF_D_READ = 40
OFF_D_ALU = 60

BITS_4 = 4
BITS_8 = 8
BITS_20 = 20
BITS_28 = 28


def parse_arguments():
    """Разбирает аргументы командной строки интерпретатора."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ")
    parser.add_argument("-i", "--input", required=True, help="Бинарный файл")
    parser.add_argument("-o", "--output", required=True, help="Выходной CSV")
    parser.add_argument(
        "-r", "--range", required=True, help="Диапазон START:END"
    )
    return parser.parse_args()


def parse_memory_range(range_str):
    """Разбирает строку вида START:END на начальный и конечный адреса."""
    try:
        parts = range_str.split(":")
        if len(parts) != RANGE_PARTS_COUNT:
            raise ValueError
        start_addr = int(parts[ZERO_VAL])
        end_addr = int(parts[ONE_VAL])
    except ValueError:
        print("Ошибка: диапазон должен быть в формате START:END.")
        sys.exit(EXIT_ERR_CODE)
    max_addr = DATA_MEMORY_SIZE - ONE_VAL
    if start_addr < ZERO_VAL or end_addr > max_addr or start_addr > end_addr:
        print(f"Ошибка: допустимые границы адресов 0..{max_addr}.")
        sys.exit(EXIT_ERR_CODE)
    return start_addr, end_addr


def load_instruction_memory(file_path):
    """Загружает машинный код из файла в отдельную память команд."""
    try:
        with open(file_path, "rb") as file_obj:
            raw_bytes = file_obj.read()
    except FileNotFoundError:
        print(f"Ошибка: файл '{file_path}' не найден.")
        sys.exit(EXIT_ERR_CODE)
    if len(raw_bytes) % COMMAND_SIZE != ZERO_VAL:
        print("Ошибка: размер бинарного файла не кратен 11 байтам.")
        sys.exit(EXIT_ERR_CODE)
    return [
        raw_bytes[idx : idx + COMMAND_SIZE]
        for idx in range(ZERO_VAL, len(raw_bytes), COMMAND_SIZE)
    ]


def extract_bits(number, offset, width):
    """Извлекает заданное число бит начиная с указанной позиции."""
    mask = (ONE_VAL << width) - ONE_VAL
    return (number >> offset) & mask


def decode_command(command_bytes):
    """Декодирует 11 байт команды в словарь с полями A, B, C, D."""
    packed = int.from_bytes(command_bytes, byteorder="little")
    opcode = extract_bits(packed, OFF_A, BITS_4)
    if opcode == OP_LOAD_CONST:
        return {
            "A": opcode,
            "B": extract_bits(packed, OFF_B, BITS_28),
            "C": extract_bits(packed, OFF_C_STD, BITS_20),
        }
    if opcode == OP_READ_MEM:
        return {
            "A": opcode,
            "B": extract_bits(packed, OFF_B, BITS_8),
            "C": extract_bits(packed, OFF_C_READ, BITS_28),
            "D": extract_bits(packed, OFF_D_READ, BITS_28),
        }
    if opcode == OP_WRITE_MEM:
        return {
            "A": opcode,
            "B": extract_bits(packed, OFF_B, BITS_28),
            "C": extract_bits(packed, OFF_C_STD, BITS_28),
        }
    if opcode == OP_NOT_EQUAL:
        return {
            "A": opcode,
            "B": extract_bits(packed, OFF_B, BITS_28),
            "C": extract_bits(packed, OFF_C_STD, BITS_28),
            "D": extract_bits(packed, OFF_D_ALU, BITS_28),
        }
    print(f"Ошибка: неизвестный код операции A={opcode}.")
    sys.exit(EXIT_ERR_CODE)


def check_memory_address(address, data_memory):
    """Проверяет, что адрес находится внутри границ памяти данных."""
    if address < ZERO_VAL or address >= len(data_memory):
        print(f"Ошибка памяти: адрес {address} вне допустимых границ.")
        sys.exit(EXIT_ERR_CODE)


def exec_read_mem(ir_cmd, data_memory):
    """Выполняет чтение из памяти со смещением (код операции 10)."""
    check_memory_address(ir_cmd["C"], data_memory)
    eff_addr = data_memory[ir_cmd["C"]] + ir_cmd["B"]
    check_memory_address(eff_addr, data_memory)
    check_memory_address(ir_cmd["D"], data_memory)
    data_memory[ir_cmd["D"]] = data_memory[eff_addr]


def exec_write_mem(ir_cmd, data_memory):
    """Выполняет косвенную запись в память (код операции 14)."""
    check_memory_address(ir_cmd["B"], data_memory)
    check_memory_address(ir_cmd["C"], data_memory)
    target_addr = data_memory[ir_cmd["C"]]
    check_memory_address(target_addr, data_memory)
    data_memory[target_addr] = data_memory[ir_cmd["B"]]


def exec_not_equal(ir_cmd, data_memory):
    """Выполняет бинарную операцию сравнения '!=' (код операции 4)."""
    check_memory_address(ir_cmd["B"], data_memory)
    check_memory_address(ir_cmd["C"], data_memory)
    check_memory_address(ir_cmd["D"], data_memory)
    res = int(data_memory[ir_cmd["C"]] != data_memory[ir_cmd["D"]])
    data_memory[ir_cmd["B"]] = res
def execute_command(ir_cmd, data_memory):
    """Выбирает и запускает обработчик для декодированной команды."""
    opcode = ir_cmd["A"]
    if opcode == OP_LOAD_CONST:
        check_memory_address(ir_cmd["B"], data_memory)
        data_memory[ir_cmd["B"]] = ir_cmd["C"]
    elif opcode == OP_READ_MEM:
        exec_read_mem(ir_cmd, data_memory)
    elif opcode == OP_WRITE_MEM:
        exec_write_mem(ir_cmd, data_memory)
    elif opcode == OP_NOT_EQUAL:
        exec_not_equal(ir_cmd, data_memory)


def run_interpreter(instruction_memory, data_memory):
    """Выполняет основной цикл интерпретации команд из памяти команд."""
    pc = ZERO_VAL
    while pc < len(instruction_memory):
        ir_cmd = decode_command(instruction_memory[pc])
        execute_command(ir_cmd, data_memory)
        pc += ONE_VAL


def save_memory_dump_csv(file_path, data_memory, start_addr, end_addr):
    """Сохраняет выбранный диапазон ячеек памяти данных в CSV-файл."""
    with open(file_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["address", "value"])
        for addr in range(start_addr, end_addr + ONE_VAL):
            writer.writerow([addr, data_memory[addr]])


def main():
    """Главная точка входа: инициализирует память и запускает программу."""
    args = parse_arguments()
    start_addr, end_addr = parse_memory_range(args.range)
    instruction_memory = load_instruction_memory(args.input)
    data_memory = [ZERO_VAL] * DATA_MEMORY_SIZE
    run_interpreter(instruction_memory, data_memory)
    save_memory_dump_csv(args.output, data_memory, start_addr, end_addr)
    print(f"Готово. Дамп ({start_addr}:{end_addr}) сохранён в '{args.output}'.")


if __name__ == "__main__":
    main()



