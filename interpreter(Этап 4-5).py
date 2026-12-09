import argparse
import csv
import sys


# Размер одной команды в байтах согласно спецификации УВМ
COMMAND_SIZE = 11
# Размер памяти данных (количество ячеек)
DATA_MEMORY_SIZE = 2048


def parse_arguments():
    # Настраиваем разбор аргументов командной строки для запуска интерпретатора
    parser = argparse.ArgumentParser(
        description="Интерпретатор для учебной виртуальной машины (Вариант 18)"
    )
    parser.add_argument(
        "-i", "--input", required=True, help="Путь к бинарному файлу с программой"
    )
    parser.add_argument(
        "-o", "--output", required=True, help="Путь к CSV-файлу для дампа памяти"
    )
    parser.add_argument(
        "-r",
        "--range",
        required=True,
        help="Диапазон адресов для дампа в формате START:END (например, 0:50)",
    )
    return parser.parse_args()


def parse_memory_range(range_str):
    # Разбираем строку вида '0:50' на начальный и конечный адреса памяти
    try:
        parts = range_str.split(":")
        if len(parts) != 2:
            raise ValueError
        start_addr = int(parts[0])
        end_addr = int(parts[1])
    except ValueError:
        print("Ошибка: диапазон адресов должен быть задан в формате START:END (например, 0:50).")
        sys.exit(1)

    if start_addr < 0 or end_addr >= DATA_MEMORY_SIZE or start_addr > end_addr:
        print(
            f"Ошибка: некорректный диапазон адресов. Допустимые границы: от 0 до {DATA_MEMORY_SIZE - 1}."
        )
        sys.exit(1)

    return start_addr, end_addr


def load_instruction_memory(file_path):
    # Загружаем машинный код из бинарного файла в отдельную память команд
    try:
        with open(file_path, "rb") as file:
            raw_bytes = file.read()
    except FileNotFoundError:
        print(f"Ошибка: бинарный файл '{file_path}' не найден.")
        sys.exit(1)

    if len(raw_bytes) % COMMAND_SIZE != 0:
        print("Ошибка: размер бинарного файла не кратен 11 байтам (файл повреждён).")
        sys.exit(1)

    # Разбиваем сплошной поток байтов на список отдельных команд по 11 байт
    instruction_memory = [
        raw_bytes[i : i + COMMAND_SIZE]
        for i in range(0, len(raw_bytes), COMMAND_SIZE)
    ]
    return instruction_memory


def extract_bits(number, offset, width):
    # Достаём нужное количество бит (width) начиная с позиции (offset)
    mask = (1 << width) - 1
    return (number >> offset) & mask


def decode_command(command_bytes):
    # Превращаем 11 байт обратно в одно большое целое число (little-endian)
    packed_number = int.from_bytes(command_bytes, byteorder="little")

    # Первые 4 бита (0..3) всегда содержат код операции A
    opcode = extract_bits(packed_number, 0, 4)

    # В зависимости от кода операции распаковываем остальные поля команды
    if opcode == 5:
        # Загрузка константы: B (биты 4..31), C (биты 32..51)
        return {
            "A": opcode,
            "B": extract_bits(packed_number, 4, 28),
            "C": extract_bits(packed_number, 32, 20),
        }
    elif opcode == 10:
        # Чтение из памяти: B (биты 4..11), C (биты 12..39), D (биты 40..67)
        return {
            "A": opcode,
            "B": extract_bits(packed_number, 4, 8),
            "C": extract_bits(packed_number, 12, 28),
            "D": extract_bits(packed_number, 40, 28),
        }
    elif opcode == 14:
        # Запись в память: B (биты 4..31), C (биты 32..59)
        return {
            "A": opcode,
            "B": extract_bits(packed_number, 4, 28),
            "C": extract_bits(packed_number, 32, 28),
        }
    elif opcode == 4:
        # Бинарная операция "!=": B (биты 4..31), C (биты 32..59), D (биты 60..87)
        return {
            "A": opcode,
            "B": extract_bits(packed_number, 4, 28),
            "C": extract_bits(packed_number, 32, 28),
            "D": extract_bits(packed_number, 60, 28),
        }
    else:
        print(f"Ошибка выполнения: неизвестный код операции A={opcode}.")
        sys.exit(1)


def check_memory_address(address, data_memory):
    # Проверяем, не вышла ли программа за пределы выделенной памяти данных
    if address < 0 or address >= len(data_memory):
        print(f"Ошибка обращения к памяти: адрес {address} выходит за границы памяти.")
        sys.exit(1)


def execute_command(ir_cmd, data_memory):
    # Выполняем декодированную команду над памятью данных
    opcode = ir_cmd["A"]

    if opcode == 5:
        # Загрузка константы C в ячейку памяти по адресу B
        addr_b = ir_cmd["B"]
        const_c = ir_cmd["C"]
        check_memory_address(addr_b, data_memory)
        data_memory[addr_b] = const_c

    elif opcode == 10:
        # Чтение из памяти со смещением
        offset_b = ir_cmd["B"]
        addr_c = ir_cmd["C"]
        addr_d = ir_cmd["D"]
        check_memory_address(addr_c, data_memory)
        base_address = data_memory[addr_c]

        effective_address = base_address + offset_b
        check_memory_address(effective_address, data_memory)
        check_memory_address(addr_d, data_memory)

        data_memory[addr_d] = data_memory[effective_address]
    elif opcode == 14:
        # Запись в память по косвенному адресу
        addr_b = ir_cmd["B"]
        addr_c = ir_cmd["C"]
        check_memory_address(addr_b, data_memory)
        check_memory_address(addr_c, data_memory)

        target_address = data_memory[addr_c]
        check_memory_address(target_address, data_memory)

        data_memory[target_address] = data_memory[addr_b]

    elif opcode == 4:
        # АЛУ: бинарная операция "!=" (не равно)
        # Сравниваем значения из ячеек C и D, результат (1 или 0) пишем в ячейку B
        addr_b = ir_cmd["B"]
        addr_c = ir_cmd["C"]
        addr_d = ir_cmd["D"]

        check_memory_address(addr_b, data_memory)
        check_memory_address(addr_c, data_memory)
        check_memory_address(addr_d, data_memory)

        first_operand = data_memory[addr_c]
        second_operand = data_memory[addr_d]

        # Преобразуем логический результат True/False в число 1 или 0
        data_memory[addr_b] = int(first_operand != second_operand)


def run_interpreter(instruction_memory, data_memory):
    # Основной цикл интерпретатора: последовательно проходим по всем командам
    program_counter = 0
    while program_counter < len(instruction_memory):
        # 1. Чтение команды из памяти команд
        raw_command = instruction_memory[program_counter]
        # 2. Декодирование в промежуточное представление
        ir_command = decode_command(raw_command)
        # 3. Выполнение команды
        execute_command(ir_command, data_memory)
        # Переходим к следующей команде
        program_counter += 1


def save_memory_dump_csv(file_path, data_memory, start_addr, end_addr):
    # Сохраняем срез памяти данных в CSV-файл (колонки: address, value)
    with open(file_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["address", "value"])
        for address in range(start_addr, end_addr + 1):
            writer.writerow([address, data_memory[address]])


def main():
    args = parse_arguments()
    start_addr, end_addr = parse_memory_range(args.range)

    # Инициализируем раздельную память команд и память данных
    instruction_memory = load_instruction_memory(args.input)
    data_memory = [0] * DATA_MEMORY_SIZE

    # Запускаем цикл интерпретации
    run_interpreter(instruction_memory, data_memory)

    # Сохраняем дамп памяти после завершения программы
    save_memory_dump_csv(args.output, data_memory, start_addr, end_addr)
    print(f"Выполнение завершено. Дамп памяти ({start_addr}:{end_addr}) сохранён в '{args.output}'.")


if __name__ == "__main__":
    main()
