# Chapter 6, Scenario 01 (v2): Juno, a productivity assistant

Level 1 of the AI Agent Workflow + GenAI Architect coding spec.
Python 3 standard library and SQLite only. Every file in `out/` was
made by running the script named below in this folder.

| Question | Files | Run |
|---|---|---|
| Q1 LLM integration, structured output (Python) | `llm_client.py` | `python3 q1_demo.py` |
| Q2 Agent and tool calling (Python) | `agent.py`, `tools.py`, `juno.py` | `python3 q2_demo.py` |
| Q3 Conversation memory (Python) | `memory.py` | `python3 q3_demo.py` |
| Q4 Persistence (SQL) | `schema.sql`, `store.py`, `queries.sql` | `python3 q4_demo.py` |
| Evaluation, 220 requests | `eval.py` (writes `juno.db`) | `python3 eval.py` then `python3 run_sql.py juno.db queries.sql` |
| Performance | `perf.py` | `python3 perf.py` |
| Tests, 20 checks | `test_juno.py` | `python3 test_juno.py` |

`mock_api.py` stands in for an LLM HTTP API. No real model is
called. It answers with one JSON action and injects faults from a
script or at stated rates (timeouts 3%, HTTP 429 2%, truncated JSON
4%, code-fenced JSON 5%, wrong shape 2%; invented tool 2%, missing
argument 3%). The weather tool is down 30% of the time in the
evaluation. Read results as "the code handles every path", not as a
real model's accuracy. Prices are assumptions.

## Dry runs
`python3 dryrun.py` prints the state at each step of the four dry runs in the book (out/dryrun.txt). Every value in the dry-run tables comes from it.

## v6 additions: production pass (Step 5.5, 5.6, 8 and 10)
| What | Files | Run |
|---|---|---|
| Guards: jittered retry with deadline, timeout, breaker, token bucket, permissions, untrusted output | `guards.py` | `python3 prod_demo.py` (out/prod_demo.txt) |
| Durable state: lease, checkpoints, idempotency keys, dead letters, expiry | `durable.py` | `python3 dryrun_prod.py` (out/dryrun_prod.txt) |
| Production agent built on both | `prod_agent.py` | used by the two scripts above |
| Debugging exercise: two meetings with Priya, three designs | `debug_dup.py` | `python3 debug_dup.py` (out/debug_dup.txt) |
| Capacity, cost and sensitivity at 1x, 10x, 100x | `scale_calc.py` | `python3 scale_calc.py` (out/scale.txt) |
| Tests, 14 checks for the guards and crash cases | `test_production.py` | `python3 test_production.py` (out/tests_prod.txt) |

Numbers are labelled in the book: [A] assumed, [D] derived by formula, [S] simulated with the mock model, [M] measured on the build machine.

## v7 additions (Step 5.7, alternative solution)

| File | What it is | Run |
|---|---|---|
| workflow.py | Fixed workflow: one classify call (mock), then a fixed path per intent | imported |
| compare_designs.py | Agent vs workflow on the 220 requests (no API faults) and 3 two-part requests | `python3 compare_designs.py` → out/compare.txt |
| dryrun_workflow.py | State behind the Step 5.7 dry run | `python3 dryrun_workflow.py` → out/dryrun_workflow.txt |
| test_workflow.py | 8 checks for the workflow | `python3 test_workflow.py` → out/tests_workflow.txt |

mock_api.plan now handles "X and Y" requests (plans X, then Y). No earlier request contains " and ", so every earlier output is unchanged (perf.py timings vary by machine).

## v8 additions (Step 5.8, TypeScript)

| File | What it is | Run |
|---|---|---|
| ts/juno_client.ts | Typed client for Juno's /run endpoint: union types per job status, run-time JSON check, receipt-based badge, timeout + one retry with one idempotency key | imported |
| ts/fake_server.ts | Scripted stand-in for /run (not a listing) | imported |
| ts/demo.ts | Old panel vs typed client on 7 server answers | `cd ts && tsc -p . && node dist/demo.js` → out/ts_demo.txt |
| ts/dryrun.ts | State behind the Step 5.8 dry run | `node dist/dryrun.js` → out/ts_dryrun.txt |
| ts/juno_client.test.ts | 8 checks | `node dist/juno_client.test.js` → out/tests_ts.txt |

Needs TypeScript (tsc 6, strict) and Node 22; no npm packages.
