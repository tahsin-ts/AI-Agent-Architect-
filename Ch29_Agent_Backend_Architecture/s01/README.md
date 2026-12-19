# Scenario 01 · Invoice Agent Runs That Survive Retries (Python + SQL)

Halyard Software (invented) runs invoice agents for 1,400 business
customers. This folder rebuilds the agent API as runs that are
created once per idempotency key, worked one saved step at a time,
paused for approval and resumed exactly once.

| File | What it is |
|---|---|
| schema.sql, queries.sql | Q1 · runs, steps, messages, tool calls, keys |
| data.py, tools.py, mock_model.py | seeded data, payments/ERP stand-ins, mocked model |
| api.py | Q2 · POST /runs, GET /runs/{id}, POST /runs/{id}/resume |
| engine.py | Q3 · the worker: one saved step at a time, recovery |
| evaluate.py | Q4 · five requirements and the fault set |
| sync_plan.py, run_eval.py | the plan as proposed, scored three ways |
| service.py | Q5 · the rebuilt service and the pilot replay |
| prod.py, incidents.py | Q6 · four pilot incidents and their fixes |
| debug_eval.py | 5.7 · the check-then-insert race |
| alt_events.py | 5.8 · event-log alternative |
| sim.py, perf.py, scale_calc.py, tests.py | Steps 7–8 and 19 checks |

No model or payment service is called: `mock_model.py` and
`tools.py` stand in for them. Run `sh run_all.sh`; outputs go to out/.
