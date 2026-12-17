#!/bin/sh
# Builds the TypeScript and writes every real output to out/.
set -e
cd "$(dirname "$0")"
tsc -p .
export NODE_NO_WARNINGS=1
for f in run_eval store dryrun incidents debug_double compare_alt sim perf scale_calc tests; do
  node "dist/$f.js" > "out/$f.txt"
  echo "out/$f.txt"
done
