# Chapter 55 light scenarios, v2 code (Chapter 6 v8 structure)

Code behind `Ch55_Light_Scenarios_v2.pdf`. Every output quoted in the book is saved in `out/`.
Python 3.11+ (standard library and SQLite only); TypeScript with Node 22.

## Scenario 01 · design · The Assistant With Three Front Doors
    python3 calc_platform.py   > out/calc_platform.txt   # cost per channel, native-model alternative, scaling, sensitivity
    python3 debug_cache.py     > out/debug_cache.txt     # debugging exercise: cached answer from a retired revision

## Scenario 02 · coding · The Torque Value From the Wrong Manual
    python3 test_v2.py         > out/tests.txt           # 17 tests: ingest, RAG, workflow, SQL, guards
    python3 test_prod.py       > out/tests_prod.txt      # 13 tests: production ingest, long-context alternative
    cd ts && /opt/node22/bin/tsc -p . && /opt/node22/bin/node dist/ask_api.test.js > ../out/tests_ts.txt   # 10 tests
    python3 dryrun.py, dryrun_prod.py, eval.py, perf.py, incidents.py, compare_designs.py, scale_calc.py, debug_rev.py
    sqlite3 :memory: < schema.sql; queries.sql holds the four report queries

## Scenario 03 · design · The Voice Agent That Talked Over Customers
    python3 calc_voice.py      > out/calc_voice.txt      # turn budget, 20,000 simulated turns, capacity, sensitivity
    python3 debug_bargein.py   > out/debug_bargein.txt   # debugging exercise: echo taken as barge-in

## Scenario 04 · trade-off · The Fan Curve No Parser Could Read
    python3 calc_vision.py     > out/calc_vision.txt     # pipeline vs vision vs router; scaling; sensitivity
    python3 debug_vision.py    > out/debug_vision.txt    # debugging exercise: thumbnails that passed the region check

## Build the PDF
    cd ../build && python3 build55_v2.py          # full book -> ../Ch55_Light_Scenarios_v2.pdf
    python3 build55_v2.py s2                      # one scenario -> /tmp/ch55_test_s2.pdf

Numbers marked [A] are assumptions, [D] derived from them, [S] from a seeded simulation, [M] measured on the build machine.
