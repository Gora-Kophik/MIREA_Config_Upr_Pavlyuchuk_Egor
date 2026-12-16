@echo off
python -m unittest discover -s tests -v
python src/assembler.py -i examples/task_example1.yaml -o out.bin --test
python src/interpreter.py -i out.bin -o dump.csv -r 10:17
