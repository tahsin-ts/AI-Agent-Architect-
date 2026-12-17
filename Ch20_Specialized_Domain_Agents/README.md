# Chapter 20 light scenarios, v2 code

Everything here runs for real; the outputs printed in Ch20_Light_Scenarios_v2.pdf come from `out/`.

## Scenario 01 (coding): The Earnings Agent That Invented a Margin
Python 3.11+, SQLite, TypeScript (Node 22).

| File | What it is |
|---|---|
| audit.sql, runsql.py | Q1: SQL audit of shipped drafts |
| ledger.py, claims.py, verify.py, guard.py | Q2 to Q4: ledger, claim extraction, verifier, compliance guard |
| resilience.py, jobs.py, desk.py | production pipeline: retries, budgets, job queue, publish desk |
| periods.py | fiscal period parser (debugging exercise fix) |
| structured.py, workflow-style alternative in compare_designs.py | coded alternative + "which solution to choose" |
| ts/desk_client.ts | Q5: TypeScript portal client |
| sim.py, audit_sim.py, desk_demo.py, debug_period.py, replay.py, scale_calc.py, perf.py, dryrun.py | demos, logs, scaling and dry runs |

Tests:
```
python3 test_fin.py          # 16/16
python3 test_production.py   # 16/16
cd ts && npx tsc -p . && node dist/desk_client.test.js   # 10/10
```

## Scenarios 02 to 04 (non-coding): worked numbers and debugging logs
In `cases/`, each prints what the PDF quotes (saved in `out/`):

| Script | Scenario | Output |
|---|---|---|
| erlang.py | shared Erlang C helper | |
| calc_clinic.py, debug_clinic.py | 02 Riverbend clinic | out/clinic.txt, out/debug_clinic.txt |
| calc_noc.py, debug_noc.py | 03 Kestrel NOC | out/noc.txt, out/debug_noc.txt |
| calc_oncall.py, debug_oncall.py | 04 on-call agent | out/oncall.txt, out/debug_oncall.txt |

All simulations are seeded, so reruns give the same numbers.

## Build
`cd ../build && python3 build_v2.py` builds the whole PDF; `python3 build_v2.py s2` builds one scenario into a temp file.
