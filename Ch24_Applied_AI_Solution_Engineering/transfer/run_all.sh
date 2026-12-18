#!/bin/sh
# Runs the six transfer-lab examples and writes their real output to out/.
cd "$(dirname "$0")"
mkdir -p out
python3 t01_gate.py > out/t01.txt
NODE_NO_WARNINGS=1 node t02_rollout.ts > out/t02.txt
python3 t03_portfolio.py > out/t03.txt
python3 t04_holdout.py > out/t04.txt
NODE_NO_WARNINGS=1 node t05_drift.ts > out/t05.txt
python3 t06_choose.py > out/t06.txt
echo "6 transfer examples run"
