#!/usr/bin/env bash
set -e

python3 -m unittest discover -s tests -v
python3 src/assembler.py -i examples/task_example1.yaml -o out.bin --test
python3 src/interpreter.py -i out.bin -o dump.csv -r 10:17
