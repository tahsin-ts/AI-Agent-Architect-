# Chapter 88 · Scenario 01 · The Restock Button That Said Yes to Nobody

TypeScript 5 (strict) on Node 22, SQLite through `node:sqlite`. No model and no browser run here:

- `minipage.ts` is a small simulated page with the Playwright locator API (`getByRole`, `getByLabel`,
  `fill`, `click`, `expect(...).toHaveText` with auto-wait). Browsers could not be downloaded on the
  build machine. The E2E test in `e2e.ts` is written as it would be for `@playwright/test`.
- React is not installed; `ui.ts` uses a 5-line `h()` that mirrors `React.createElement`.
- `route.ts` is shaped as a Next.js App Router handler: `POST(Request) -> Response`.

| File | What it is |
|---|---|
| `src/contract.ts` | Q1 · the contract both agents build from, and `validate()` |
| `src/route.ts` | Q2 · the route handler |
| `schema.sql`, `queries.sql`, `src/db.ts`, `src/store.ts` | Q3 · tables, schema probe, measure and recover |
| `src/ui.ts` | Q4 · the restock form, submit handler and accessibility check |
| `src/e2e.ts`, `src/minipage.ts`, `src/apps.ts` | Q5 · end-to-end tests on the simulated page |
| `src/prod_route.ts` | Q6 · production route |
| `src/legacy.ts` | what the two agents first shipped |
| `src/alt_pact.ts` | 5.7 · consumer-driven contract tests |
| `src/incidents.ts`, `src/debug_double.ts`, `src/sim.ts` | 5.4, 5.6, Step 7 |
| `src/tests.ts` | 15 checks |

    npm install            # typescript and @types/node
    sh run_all.sh          # builds, then writes every output to out/
    node dist/tests.js     # 15 checks

Larkspur Commerce, its stores and every figure are invented.
