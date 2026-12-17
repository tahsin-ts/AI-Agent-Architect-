#!/bin/sh
# Runs the six worked-transfer examples and saves what the chapter prints.
set -e
cd "$(dirname "$0")"
mkdir -p out
node t01_booking.ts > out/t01.txt
for n in 02_match 03_release 04_outcome 05_authorize 06_route; do
  python3 "t$n.py" > "out/t${n%%_*}.txt"
done
echo "all six examples ran; outputs in out/"
