# Scenario 02 · The Quote Assistant Nobody Opened

TypeScript on Node 22 (uses the built-in `node:sqlite`). No model is
called: `src/extract.ts` stands in for the model that reads a quote
email, and `src/data.ts` builds the same seeded catalog and 2,960
quote emails every run.

| File | What it shows |
|---|---|
| src/contract.ts | Q1: the panel's request/response contract and validator |
| schema.sql, queries.sql, src/catalog.ts | Q2: CRM catalog, successors, account prices |
| src/panel.ts | Q3: the draft service behind the CRM side panel |
| src/feedback.ts | Q4: per-line feedback and honest acceptance |
| src/readiness.ts | Q5: production readiness review as code |
| src/rollout.ts | Q6: branch-by-branch rollout with guards |
| src/oldtool.ts, src/incidents.ts | the old separate page and its four incidents |
| src/debug_accept.ts | 5.7: the 96.8% "acceptance" bug |
| src/alt_inbox.ts | 5.8: draft on arrival vs on demand |
| src/sim.ts, src/perf.ts, src/scale_calc.ts | Steps 7-8 |
| src/tests.ts | 19 checks |

Run: `npm install` (TypeScript and @types/node), then `sh run_all.sh`.
