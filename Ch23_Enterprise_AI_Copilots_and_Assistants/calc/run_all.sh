#!/bin/sh
# Writes each calculation's output to out/, then runs the checks.
cd "$(dirname "$0")"
mkdir -p out
for s in s03_calc s04_calc s05_calc s06_calc; do
  python3 "$s.py" > "out/$s.txt" || exit 1
done
python3 -m pytest -q test_calc.py | tail -1 | tee out/tests.txt
