#!/bin/sh
# Runs every Scenario 01 program and saves its output in out/.
set -e
cd "$(dirname "$0")"
mkdir -p out
for p in data mock_model api engine run_eval service prod incidents \
         debug_eval alt_events sim perf scale_calc tests; do
  python3 "$p.py" > "out/$p.txt"
  echo "ok  $p"
done
