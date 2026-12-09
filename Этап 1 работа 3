import argparse
import sys
import yaml


# Словарь с описанием всех команд нашей виртуальной машины.
# Для каждой команды храним её код (поле A) и список нужных аргументов.
COMMANDS_SPEC = {
    "load_const": {"opcode": 5, "fields": ["B", "C"]},
    "read_mem": {"opcode": 10, "fields": ["B", "C", "D"]},
    "write_mem": {"opcode": 14, "fields": ["B", "C"]},
    "not_equal": {"opcode": 4, "fields": ["B", "C", "D"]},
}


def parse_arguments():
    # Создаём парсер для чтения аргументов из командной строки
    parser = argparse.ArgumentParser(
        description="Ассемблер для учебной виртуальной машины (Вариант 18)"
    )
    # Добавляем обязательный аргумент — путь к исходному файлу с кодом
    parser.add_argument(
        "-i", "--input", required=True, help="Путь к исходному YAML-файлу"
    )
    # Добавляем обязательный аргумент — путь, куда сохранять бинарный файл
    parser.add_argument(
        "-o", "--output", required=True, help="Путь к выходному бинарному файлу"
    )
    # Добавляем флаг режима тестирования (если указать --test, значение станет True)
    parser.add_argument(
        "-t", "--test", action="store_true", help="Включить режим тестирования"
    )
    return parser.parse_args()


def load_yaml_program(file_path):
    # Открываем текстовый файл в кодировке UTF-8 и загружаем данные из YAML
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except FileNotFoundError:
        print(f"Ошибка: файл '{file_path}' не найден.")
        sys.exit(1)
    except yaml.YAMLError as err:
        print(f"Ошибка синтаксиса YAML: {err}")
        sys.exit(1)

    # Проверяем, что в файле есть главный ключ 'program' и внутри него список
    if not isinstance(data, dict) or "program" not in data:
        print("Ошибка: в YAML-файле должен быть корневой список 'program'.")
        sys.exit(1)

    return data["program"]


def translate_to_ir(raw_commands):
    # Список, в который мы будем складывать команды во внутреннем представлении
    intermediate_representation = []

    # Проходим по каждой команде из загруженного файла с подсчётом номера строки
    for index, item in enumerate(raw_commands, start=1):
        if not isinstance(item, dict) or "cmd" not in item:
            print(f"Ошибка в команде №{index}: не указано имя команды ('cmd').")
            sys.exit(1)

        cmd_name = item["cmd"]
        # Проверяем, существует ли такая команда в нашей спецификации
        if cmd_name not in COMMANDS_SPEC:
            print(f"Ошибка в команде №{index}: неизвестная команда '{cmd_name}'.")
            sys.exit(1)

        spec = COMMANDS_SPEC[cmd_name]
        # Создаём словарь для текущей команды и сразу записываем код операции A
        ir_command = {"A": spec["opcode"]}

        # Проверяем наличие всех нужных полей (B, C, D) и сохраняем их как целые числа
        for field in spec["fields"]:
            if field not in item:
                print(
                    f"Ошибка в команде №{index} ('{cmd_name}'): отсутствует поле '{field}'."
                )
                sys.exit(1)
            ir_command[field] = int(item[field])

        # Добавляем готовую команду в общий список
        intermediate_representation.append(ir_command)

    return intermediate_representation


def print_test_output(ir_program):
    # Выводим каждую команду в формате 'A=..., B=..., C=...', как в спецификации
    for cmd in ir_program:
        parts = [f"{key}={value}" for key, value in cmd.items()]
        print(", ".join(parts))


def main():
    # Получаем настройки запуска от пользователя
    args = parse_arguments()

    # Читаем исходный YAML-файл
    raw_program = load_yaml_program(args.input)

    # Переводим команды во внутреннее представление
    ir_program = translate_to_ir(raw_program)

    # Если передан флаг тестирования, печатаем результат на экран
    if args.test:
        print_test_output(ir_program)

    # Заглушка для выходного файла на первом этапе (создаём пустой файл)
    with open(args.output, "wb") as out_file:
        pass


if __name__ == "__main__":
    main()

