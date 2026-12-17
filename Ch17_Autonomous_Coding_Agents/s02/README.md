# Chapter 17 · Scenario 02 · The Rename That Changed the Mobile App (v2 code)

Python 3.13, standard library only; TypeScript 6 on Node 22 for `ts/`. No model is called: the
scenario is about the tools a coding agent uses on a repository. `repo/` is the 9-file sample shop.

| Step | File | What it shows |
|---|---|---|
| 5.1 | symindex.py | definitions and names resolved through imports and aliases |
| 5.2 | navigate.py, nav_eval.py | callers, reach, repo map; grep vs index on five questions |
| 5.3 | rename.py, repo_io.py, rename_demo.py | text replace vs symbol rename, verified |
| 5.4 | schema.sql, queries.sql, store.py | the index in SQLite, recursive reach |
| 5.5 | prod_index.py, prod_rename.py, incidents.py | production rename and five incidents |
| 5.6 | relimport.py, debug_relimport.py | debugging exercise: relative imports |
| 5.7 | alt_scoped.py, compare_alt.py | alternative: scoped token replace |
| 5.8 | ts/contract.ts | the mobile team's contract check |
| 7 | sim.py | 200 generated repositories x 3 designs |
| 8 | perf.py, scale_calc.py | index build on the standard library; scaling |

Run, in this folder:

    python3 nav_eval.py && python3 rename_demo.py && python3 store.py
    python3 incidents.py && python3 debug_relimport.py && python3 compare_alt.py
    python3 sim.py            # about 2 minutes
    python3 perf.py && python3 scale_calc.py
    python3 test_v2.py && python3 test_prod.py
    python3 make_snapshots.py && cd ts && tsc -p . && node dist/contract.test.js && node dist/demo.js

Every output used in the book is in `out/`.
