# Scenario 01 · The Demo That Scored 94% on Fifty Emails

Python 3.10+ and SQLite (standard library only). No model is called:
`mock_model.py` stands in for the classifier, and `data.py` builds the
same seeded 12-week inbox (25,200 emails) every run.

| File | What it shows |
|---|---|
| spec.py | Q1: business problem turned into tasks, each with a metric, fallback and owner |
| schema.sql, queries.sql, evalset.py | Q2: baseline per intent and a stratified eval set |
| metrics.py, run_eval.py | Q3: KPI, quality bar and guardrails as code; why the demo misled |
| policy.py, poc.py | Q4-Q5: thresholds from the eval set; the rebuilt POC |
| prod.py, incidents.py | Q6: the four pilot incidents and the production fixes |
| debug_leak.py | 5.7: threshold tuned and scored on the same emails |
| alt_rules.py | 5.8: rules-first alternative and the hybrid |
| sim.py | Step 7: five designs over twelve weeks |
| perf.py, scale_calc.py | Step 8: stage timings and 1x/3x/10x numbers |
| tests.py | 19 checks |

Run everything: `sh run_all.sh` (outputs land in `out/`).
