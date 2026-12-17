# Chapter 25, light scenarios v2: code

Every number and every output box in `Ch25_Light_Scenarios_v2.pdf` comes
from a script in this folder. Python 3 standard library and SQLite only,
plus Node 22 and TypeScript for `ts/`. Each file in `out/` was made by
running the script named below in this folder.

No real model, switch or push tool is called. `mock_model.py` gives
canned model answers per intent and attempt, and `fake_device.py`
stands in for the push tool and one branch switch. All sites, IPAM
records, logs and rates are synthetic. Read results as "the code
handles every path", not as a real model's accuracy. Prices are
assumptions.

## Scenario 01 (coding): network change copilot, branch 47

| What | Files | Run (output) |
|---|---|---|
| Q1 Which changes fail (SQL) | `change_log_sim.py` (writes `changes.db`), `q1.sql` | `python3 change_log_sim.py && python3 run_sql.py changes.db q1.sql` (out/q1.txt) |
| Q2 Parse and diff configs, ACLs | `netcfg.py` | used by the scripts below |
| Q3 Validation gate and risk score | `validate.py` | used by the scripts below |
| Q4 Generate, check, repair, route | `pipeline.py`, `mock_model.py`, `site47.py` | `python3 pipeline.py` (out/pipeline.txt) |
| Q5 Release with lease, base check, rollback | `release.py`, `fake_device.py` | `python3 prod_demo.py` (out/prod_demo.txt) |
| Production guards | `guards.py` | used by `prod_demo.py` |
| Dry runs | `dryrun.py` | `python3 dryrun.py` (out/dryrun.txt) |
| Debugging exercise, stale base | `debug_stale.py` | `python3 debug_stale.py` (out/debug_stale.txt) |
| Alternative: golden templates | `templates.py`, `compare_designs.py` | `python3 compare_designs.py` (out/compare_designs.txt) |
| Incident replay and fault injection | `replay.py` | `python3 replay.py` (out/replay.txt) |
| Gate speed as configs grow | `perf.py` | `python3 perf.py` (out/perf.txt) |
| Scaling, cost, sensitivity | `scale_calc.py` | `python3 scale_calc.py` (out/scale.txt) |
| TypeScript review client (Step 5.8) | `ts/review_client.ts`, `ts/fake_server.ts`, `ts/demo.ts` | `cd ts && npx tsc -p . && node dist/demo.js` (out/ts_demo.txt) |

Tests (30 Python, 8 TypeScript):

```
python3 test_validate.py      # 12, out/tests_validate.txt
python3 test_production.py    # 12, out/tests_prod.txt
python3 test_templates.py     # 6,  out/tests_templates.txt
cd ts && npx tsc -p . && node --test dist/review_client.test.js   # 8, out/ts_tests.txt
```

## Scenarios 02 to 04 (non-coding): the numbers behind them

| Scenario | Script | Output |
|---|---|---|
| 02 Case study, clinical scribe: audit rates, sample sizes, ROI, scaling | `calc_scribe.py` | out/calc_scribe.txt |
| 02 Debugging exercise, grounding check v2.3 to v2.5 (seeded sim) | `debug_scribe.py` | out/debug_scribe.txt |
| 03 Concept, research assistant: error rates, review load, net value | `calc_research.py` | out/calc_research.txt |
| 03 Debugging exercise, verifier session bug (seeded sim) | `debug_research.py` | out/debug_research.txt |
| 04 System design, plant maintenance assistant: load, storage, gates, return | `calc_maint.py` | out/calc_maint.txt |
| 04 Debugging exercise, Plant 6 edge sync (seeded sim) | `debug_maint.py` | out/debug_maint.txt |

Numbers are labelled in the book: [A] assumed, [D] derived by formula,
[S] simulated with a fixed seed, [M] measured on the build machine.

## Rebuilding the PDF

`cd ../build && python3 build_v2.py` writes `../Ch25_Light_Scenarios_v2.pdf`.
`python3 build_v2.py s2 s3` builds only those scenarios into `build/`.
