#!/bin/sh
# Runs every script and writes its output to out/, then the tests.
cd "$(dirname "$0")"
mkdir -p out
for s in web run_eval dryrun incidents debug_cache compare_alt sim \
         perf scale_calc; do
  python3 "$s.py" > "out/$s.txt" || exit 1
done
python3 -m pytest -v -p no:cacheprovider test_s02.py 2>&1 \
  | sed -n 's/^test_s02.py::\(test_[a-z0-9_]*\) PASSED.*/ok   \1/p; s/^=* \([0-9]* passed\).*/\1/p' \
  | tee out/tests.txt
