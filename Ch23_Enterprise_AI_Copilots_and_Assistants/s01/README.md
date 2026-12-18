# Scenario 01 · Claims Knowledge Copilot for Handlers

Python 3.10+ and SQLite (standard library only). No model is called:
`mock_model.py` stands in for the language model, and `data.py` builds
the same seeded library (1,203 documents, 4,238 paragraphs, 7 access
groups, two wording editions) every run.

| File | What it shows |
|---|---|
| schema.sql, queries.sql, data.py | Q1: documents, editions and access groups as data |
| retrieve.py | Q2: permission-aware retrieval (pre-filter) vs the vendor's post-filter |
| mock_model.py, answer.py | Q3: grounded answers, citation check, neutral refusal |
| evaluate.py, run_eval.py | Q4: five requirements as code, scored per persona; the vendor plan scored |
| copilot.py | Q5: the rebuilt copilot and a cache keyed on what the asker may read |
| prod.py, incidents.py | Q6: the four pilot incidents and the production fixes |
| debug_eval.py | 5.7: an evaluation run as the admin account hides every leak |
| alt_indexes.py | 5.8: one index per access group instead of one shared index |
| sim.py | Step 7: five designs over the pilot fortnight |
| perf.py, scale_calc.py | Step 8: stage timings and 1x/3x/10x numbers |
| tests.py | 18 checks |

Run everything: `sh run_all.sh` (outputs land in `out/`).
