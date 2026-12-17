# Chapter 17 · Scenario 01 · The Agent That Made the Tests Pass (v2 code)

Python 3.13, standard library only; TypeScript 6 on Node 22 for `ts/`. No model runs here:
`mock_coder.py` replays scripted candidate patches, and the "test-writer" spec tests are written by hand.

| Step | File | What it shows |
|---|---|---|
| 5.1 | observe.py | the first 600 characters vs a compressed observation |
| 5.2 | sandbox.py | temp folder, timeout, empty environment, a hash seed per run |
| 5.3 | guards.py, loop.py, run_eval.py | guards, today's loop vs the guarded loop on 8 tasks |
| 5.4 | schema.sql, queries.sql, store.py | SQL on one simulated week |
| 5.5 | prod_sandbox.py, prod_fixer.py, incidents.py | the production Fixer and five incidents |
| 5.6 | workspace.py, debug_cache.py | debugging exercise: stale bytecode in a reused workspace |
| 5.7 | alt_gate.py, compare_alt.py | alternative: today's loop plus a held-out-test gate |
| 5.8 | ts/flagdiff.ts | the review bot that reads the Fixer's diff |
| 7 | sim.py | 300 tasks x 3 designs, cached real executions |
| 8 | perf.py, scale_calc.py | cost of the loop's parts; 1x/3x/10x and sensitivity |

Run, in this folder:

    python3 run_eval.py
    python3 sim.py && python3 store.py
    python3 incidents.py && python3 debug_cache.py && python3 compare_alt.py
    python3 dryrun.py && python3 perf.py && python3 scale_calc.py
    python3 test_v2.py && python3 test_prod.py
    python3 make_diffs.py && cd ts && tsc -p . && node dist/flagdiff.test.js && node dist/demo.js

Every output used in the book is in `out/`.
