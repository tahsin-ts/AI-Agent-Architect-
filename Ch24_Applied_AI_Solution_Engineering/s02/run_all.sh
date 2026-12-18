#!/bin/sh
# Builds the TypeScript and writes every real output to out/.
set -e
cd "$(dirname "$0")"
tsc -p .
export NODE_NO_WARNINGS=1
mkdir -p out
for f in run_eval incidents readiness rollout debug_accept alt_inbox \
         sim perf scale_calc tests; do
  node "dist/$f.js" > "out/$f.txt"
  echo "ok  $f"
done
