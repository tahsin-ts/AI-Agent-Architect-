#!/bin/sh
# Runs the six transfer-lab examples and writes their real output to out/.
cd "$(dirname "$0")"
mkdir -p out
python3 t01_resume.py > out/t01.txt
NODE_NO_WARNINGS=1 node t02_lanes.ts > out/t02.txt
NODE_NO_WARNINGS=1 node t03_resume.ts > out/t03.txt
python3 t04_tokens.py > out/t04.txt
python3 t05_inbox.py > out/t05.txt
python3 t06_history.py > out/t06.txt
echo "6 transfer examples run"
