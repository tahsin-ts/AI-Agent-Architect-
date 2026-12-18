# Chapter 23 · Worked transfer labs

One short example per scenario, used in the worked transfer lab at the end of it.
Model calls and outside services are not used; model answers are mocked and every number is assumed [A] or seeded [S].

| File | Lab | Language |
|---|---|---|
| t01_walls.py | Matter copilot: ethical walls applied in SQL before retrieval, cited answers | Python + SQL |
| t02_metrics.ts | Store managers' data questions: agreed metrics, checked plans, region filter | TypeScript |
| t03_handover.py | Energy supplier assistant: tiers, cards, vulnerable customers, storm sizing | Python |
| t04_context.ts | Helpdesk reply copilot: context inside token and time budgets, secrets dropped | TypeScript |
| t05_rules.py | Expense copilot: approval rules and split detection outside the model | Python |
| t06_sync.py | Guideline search: sync count check, current versions first | Python |

Run: `sh run_all.sh` (Python 3, Node 22 with type stripping). Output goes to `out/`.
