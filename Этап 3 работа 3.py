#Важноотметить, что в данном этапе работы изменения в данный файл не вносятся 
import argparse
import sys
import yaml


# Описание всех команд УВМ: код операции (A), поля, их битовые смещения и максимальная ширина в битах
COMMANDS_SPEC = {
    "load_const": {
        "opcode": 5,
        "layout": [("B", 4, 28), ("C", 32, 20)],
    },
    "read_mem": {
        "opcode": 10,
        "layout": [("B", 4, 8), ("C", 12, 28), ("D", 40, 28)],
    },
    "write_mem": {
        "opcode": 14,
        "layout": [("B", 4, 28), ("C", 32, 28)],
    },
    "not_equal": {
        "opcode": 4,
        "layout": [("B", 4, 28), ("C", 32, 28), ("D", 60, 28)],
    },
}

# Обратный словарь: по коду операции A находим имя команды для упаковки
OPCODE_TO_NAME = {spec["opcode"]: name for name, spec in COMMANDS_SPEC.items()}


def parse_arguments():
    # Настраиваем чтение параметров запуска из командной строки
    parser = argparse.ArgumentParser(
        description="Ассемблер для учебной виртуальной машины (Вариант 18)"
    )
    parser.add_argument(
        "-i", "--input", required=True, help="Путь к исходному YAML-файлу"
    )
    parser.add_argument(
        "-o", "--output", required=True, help="Путь к выходному бинарному файлу"
    )
    parser.add_argument(
        "-t", "--test", action="store_true", help="Включить режим тестирования"
    )
    return parser.parse_args()


def load_yaml_program(file_path):
    # Читаем исходный YAML-файл с текстом программы
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except FileNotFoundError:
        print(f"Ошибка: файл '{file_path}' не найден.")
        sys.exit(1)
    except yaml.YAMLError as err:
        print(f"Ошибка синтаксиса YAML: {err}")
        sys.exit(1)

    if not isinstance(data, dict) or "program" not in data:
        print("Ошибка: в YAML-файле должен быть корневой список 'program'.")
        sys.exit(1)

    return data["program"]


def translate_to_ir(raw_commands):
    # Переводим текстовые команды во внутреннее представление (список словарей)
    intermediate_representation = []

    for index, item in enumerate(raw_commands, start=1):
        if not isinstance(item, dict) or "cmd" not in item:
            print(f"Ошибка в команде №{index}: не указано имя команды ('cmd').")
            sys.exit(1)

        cmd_name = item["cmd"]
        if cmd_name not in COMMANDS_SPEC:
            print(f"Ошибка в команде №{index}: неизвестная команда '{cmd_name}'.")
            sys.exit(1)

        spec = COMMANDS_SPEC[cmd_name]
        ir_command = {"A": spec["opcode"]}

        # Проверяем наличие всех нужных полей и их допустимый диапазон значений
        for field, _, bit_width in spec["layout"]:
            if field not in item:
                print(
                    f"Ошибка в команде №{index} ('{cmd_name}'): отсутствует поле '{field}'."
                )
                sys.exit(1)

            value = int(item[field])
            max_value = (1 << bit_width) - 1
            if value < 0 or value > max_value:
                print(
                    f"Ошибка в команде №{index} ('{cmd_name}'): значение {value} в поле '{field}' не помещается в {bit_width} бит."
                )
                sys.exit(1)

            ir_command[field] = value

        intermediate_representation.append(ir_command)

    return intermediate_representation


def encode_command(ir_command):
    # Собираем одно большое число, сдвигая каждое поле на его позицию в битах
    opcode = ir_command["A"]
    cmd_name = OPCODE_TO_NAME[opcode]
    layout = COMMANDS_SPEC[cmd_name]["layout"]

    # Код операции A всегда занимает самые младшие биты (0-3)
    packed_number = opcode

    # Накладываем остальные поля через побитовый сдвиг влево и побитовое ИЛИ
    for field, bit_offset, _ in layout:
        packed_number |= ir_command[field] << bit_offset

    # Превращаем собранное число в ровно 11 байт (младший байт идёт первым)
    return packed_number.to_bytes(11, byteorder="little")


def translate_to_machine_code(ir_program):
    # Собираем машинный код всей программы в единую последовательность байтов
    machine_code = bytearray()
    for ir_command in ir_program:
        machine_code.extend(encode_command(ir_command))
    return bytes(machine_code)


def print_test_bytes(machine_code):
    # Разбиваем общий поток байтов на команды по 11 байт и печатаем в формате 0xXX
    for i in range(0, len(machine_code), 11):
        chunk = machine_code[i : i + 11]
        formatted_bytes = ", ".join(f"0x{byte:02X}" for byte in chunk)
        print(formatted_bytes)


def main():
    args = parse_arguments()

    # Шаг 1: чтение YAML и перевод в промежуточное представление
    raw_program = load_yaml_program(args.input)
    ir_program = translate_to_ir(raw_program)

    # Шаг 2: перевод промежуточного представления в машинный код
    machine_code = translate_to_machine_code(ir_program)

    # Записываем готовые байты в выходной бинарный файл
    with open(args.output, "wb") as out_file:
        out_file.write(machine_code)

    # Выводим размер сгенерированного файла в байтах
    print(f"Размер выходного файла: {len(machine_code)} байт")

    # В режиме тестирования выводим байты на экран как в спецификации
    if args.test:
        print_test_bytes(machine_code)


if __name__ == "__main__":
    main()
