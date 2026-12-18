# Chapter 24 · Worked transfer labs

One short example per scenario, used in the worked transfer lab at the end of it.
Model calls and outside services are not used; every number is assumed [A] or seeded [S].

| File | Lab | Language |
|---|---|---|
| t01_gate.py | Referral triage: gate each class on a fair eval set | Python |
| t02_rollout.ts | Clause panel: staged rollout with guards and rollback | TypeScript |
| t03_portfolio.py | Six council ideas: gates, then expected value | Python |
| t04_holdout.py | Baggage voice bot: value from a holdout | Python |
| t05_drift.ts | Claims classifier: weekly audit and new-word alarm | TypeScript |
| t06_choose.py | Hotel concierge: prompt, RAG, fine-tune, agent or a mix | Python |

Run: `sh run_all.sh` (Python 3, Node 22 with type stripping). Output goes to `out/`.
