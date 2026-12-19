# Scenario 02 · Month-End Run Queue and Worker Pool

TypeScript (Node 22, built-in `node:sqlite`) and SQL. No model is called:
model steps are timed waits inside a virtual clock (`src/clock.ts`), so
four simulated hours of month-end run in seconds. `src/data.ts` builds
the same seeded month-end every run (40 accounts, 7,717 jobs, 30,534
model steps across two providers).

| File | What it shows |
|---|---|
| schema.sql, queries.sql, src/data.ts | Q1: jobs, account counters, callback outbox; the month-end workload |
| src/queue.ts | Q2: claim with a lease and a fence; beat, save, finish, retry, park |
| src/limits.ts | Q3: permits per model provider; capped backoff with jitter |
| src/world.ts, src/evaluate.ts, src/run_eval.ts | Q4: hosts, providers and faults; five requirements as code |
| src/plan.ts | the plan as proposed (FIFO, polling, retry every second) |
| src/pool.ts | Q5: the rebuilt worker pool |
| src/prod.ts, src/incidents.ts | Q6: the four pilot incidents and the production fixes |
| src/debug_eval.ts | 5.7: a lease converted to milliseconds twice |
| src/alt_dispatch.ts | 5.8: an in-memory dispatcher instead of the SQL claim |
| src/sim.ts | Step 7: four designs on the month-end pilot |
| src/perf.ts, src/scale_calc.ts | Step 8: per-call timings and 1x/3x/10x numbers |
| src/tests.ts | 20 checks |

Run everything: `npm install` once (TypeScript compiler only), then
`sh run_all.sh` (outputs land in `out/`). `incidents` takes about two
minutes.
