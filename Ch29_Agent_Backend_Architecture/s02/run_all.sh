#!/bin/sh
# Builds the TypeScript and runs every Scenario 02 program,
# saving its output in out/.
set -e
cd "$(dirname "$0")"
npx tsc -p .
export NODE_NO_WARNINGS=1
mkdir -p out
for p in data run_eval pool prod incidents debug_eval alt_dispatch \
         sim perf scale_calc tests; do
  node "dist/$p.js" > "out/$p.txt"
  echo "ok  $p"
done
