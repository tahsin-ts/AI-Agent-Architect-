# Scenario 02 · Finance Analytics Copilot for Regional Managers

TypeScript (Node 22, built-in `node:sqlite`) and SQL. No model is called:
`src/mock_model.ts` stands in for the language model, and `src/data.ts`
builds the same seeded finance warehouse (20 months, 5 regions,
3 products, 6,000 customers, 18,653 claims) every run.

| File | What it shows |
|---|---|
| schema.sql, queries.sql, src/data.ts | Q1: the warehouse, the finance pack, staff regions and cover |
| src/semantic.ts | Q2: the semantic layer: metrics defined once, plans compiled to parameterised SQL |
| src/guard.ts | Q3: read-only, one statement, no personal data, row limit, cost budget |
| src/evaluate.ts, src/run_eval.ts | Q4: five requirements as code, scored per persona against the pack |
| src/copilot.ts | Q5: the rebuilt copilot (plan, regions, compile, guard, suppress, chart) |
| src/prod.ts, src/incidents.ts | Q6: the four pilot incidents and the production fixes |
| src/debug_eval.ts | 5.7: an average of ratios that disagrees with the pack |
| src/alt_raw_sql.ts | 5.8: hardened text-to-SQL instead of a semantic layer |
| src/sim.ts | Step 7: four designs over the pilot fortnight |
| src/perf.ts, src/scale_calc.ts | Step 8: stage timings and 1x/3x/10x numbers |
| src/tests.ts | 20 checks |

Run everything: `npm install` once (TypeScript compiler only), then
`sh run_all.sh` (outputs land in `out/`).
