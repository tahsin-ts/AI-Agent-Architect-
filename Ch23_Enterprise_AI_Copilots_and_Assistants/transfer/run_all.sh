#!/bin/sh
# Runs the six transfer-lab examples and writes their real output to out/.
cd "$(dirname "$0")"
mkdir -p out
python3 t01_walls.py > out/t01.txt
NODE_NO_WARNINGS=1 node t02_metrics.ts > out/t02.txt
python3 t03_handover.py > out/t03.txt
NODE_NO_WARNINGS=1 node t04_context.ts > out/t04.txt
python3 t05_rules.py > out/t05.txt
python3 t06_sync.py > out/t06.txt
echo "6 transfer examples run"
