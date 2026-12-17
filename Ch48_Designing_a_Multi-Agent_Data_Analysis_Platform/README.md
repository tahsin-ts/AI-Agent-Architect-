# Chapter 48 · Scenario 02 code (v2): Analyst Desk

Python 3.11+ (standard library only), Node 22 and TypeScript 5 for `ts/`. No language model runs:
`mock_model.py`, `mock_api.py` and `intents.py` return scripted model output, so every run
measures the guard, the checks and the production code. Real outputs are in `out/`.

| Step | File | What it is |
|---|---|---|
| setup | `make_db.py` | builds `shop.db` (2,000 customers, 8,979 orders, 22,572 items) |
| 5.1 | `q1_revenue.sql` | Q1: the fan-out fix, shipped vs fixed columns (SQL) |
| 5.2 | `guard.py`, `guard_demo.py` | Q2: read-only, authorizer, row cap, timeout |
| 5.3 | `validate.py`, `validate_demo.py` | Q3: control totals, range checks, grain hints |
| 5.4 | `agent.py`, `eval.py` | Q4: the loop with feedback and badges; 8-question eval |
| 5.5 | `scope.py` | Q5a: each query in the user's region, no email column |
| 5.5 | `guards.py` | Q5b: retry with jitter and deadline, breaker, token bucket |
| 5.5 | `prod_agent.py`, `audit.sql` | Q5c: the production answer path with cache and audit |
| 5.5 | `deliver.py`, `chat_service.py` | Q5d: the Monday report posted once |
| 5.5 | `prod_demo.py` | the launch-week incidents replayed |
| 5.6 | `debug_cache.py` | debugging exercise: the cache that crossed regions |
| 5.7 | `metric_api.py`, `compare_designs.py` | alternative: semantic-layer compiler, router |
| 5.8 | `ts/answer_client.ts` | Q7: typed BI panel client (TypeScript) |
| 8 | `perf.py`, `scale_calc.py` | [M] timings and the scaling numbers |
| 10 | `sim_day.py`, `queries.sql` | a seeded Monday and the monitoring queries |

Run everything:

```
python3 make_db.py
python3 guard_demo.py; python3 validate_demo.py; python3 eval.py
python3 prod_demo.py; python3 debug_cache.py; python3 compare_designs.py
python3 dryrun.py; python3 perf.py; python3 scale_calc.py
python3 sim_day.py; python3 run_queries.py queries.sql out/audit_day.db
python3 test_agent.py; python3 test_production.py; python3 test_metric_api.py
python3 export_answers.py
cd ts && tsc -p . && node dist/demo.js && node dist/answer_client.test.js
```

Tests: 12 (agent) + 12 (production) + 8 (compiler) Python checks, 8 TypeScript checks.

## Worked numbers for Scenarios 01, 03 and 04

These scripts print the numbers used in the design and trade-off scenarios. All inputs are assumptions
stated at the top of each script; the `debug_*` scripts are seeded simulations. Outputs are saved in `out/`.

| Script | Scenario | What it prints |
|---|---|---|
| `calc_platform.py` | 01 | Cost, time and model calls per route; scaling to 10x and 100x; cost sensitivity |
| `debug_retrieval.py` | 01 | Gold-set replay with a stale retrieval index after a metric change, and after the fix |
| `calc_sandbox.py` | 03 | Sessions held, memory, hosts, cost, warm-pool size; scaling and sensitivity |
| `debug_pool.py` | 03 | Start waits per minute in a Monday 09:00 burst, as shipped and with pre-warming |
| `calc_charts.py` | 04 | Spec only, code only and router compared; defects a day; scaling and sensitivity |
| `debug_charts.py` | 04 | Chart lint before and after a renderer default change, and the fix |

Run: `python3 calc_platform.py > out/calc_platform.txt` (same pattern for the others).
