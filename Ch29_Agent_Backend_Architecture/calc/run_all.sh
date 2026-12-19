#!/bin/sh
# Runs the worked-number scripts for Scenarios 03 to 06 into out/.
set -e
cd "$(dirname "$0")"
mkdir -p out
for p in s03_calc s04_calc s05_calc s06_calc test_calc; do
  python3 "$p.py" > "out/$p.txt"
  echo "ok  $p"
done
