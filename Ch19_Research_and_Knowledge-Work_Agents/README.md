# Chapter 19 light scenarios, v2 code

Code for `Ch19_Light_Scenarios_v2.pdf` (Ch6 v8 structure). Everything here was run;
each script's real output is saved in `out/`.

## Scenario 02 · Six Sources, One Press Release (coding, 19.4)

Python 3 (standard library, NumPy for MinHash), TypeScript (tsc + Node 22), SQL (SQLite).

| File | What it is |
| --- | --- |
| `corpus.json`, `extract.py` | Six sources about one press release; claim extraction |
| `origins.py`, `origins_fix.py`, `minhash.py` | Group sources by origin; footer-safe fix; near-duplicate search |
| `verdict.py` | Verdict per claim from independent origins (and the naive count rule) |
| `brief.py`, `brief_json.py` | Brief with verdicts and evidence |
| `fakeweb.py`, `fetch.py`, `store.py`, `runner.py`, `prod_brief.py` | Production job: fetch guards, rate limit, breaker, durable store, publish once |
| `audit.sql`, `run_sql.py`, `audit_sim.py`, `audit.db` | Audit of the old VERIFIED rule in SQL |
| `debug_dup.py`, `replay.py` | Debugging exercise and replay |
| `perf.py`, `scale.py`, `scale_calc.py` | Timing and scaling numbers |
| `dryrun*.py` | Dry runs shown under the listings |
| `ts/` | TypeScript viewer for the brief (`brief_view.ts`, tests, fake server) |

Tests:

```
python3 test_verify.py        # 12/12
python3 test_production.py    # 12/12
cd ts && npx tsc -p . && node dist/brief_view.test.js   # 8/8
python3 run_sql.py audit.sql
```

## Worked numbers for the design scenarios

| File | Scenario |
| --- | --- |
| `calc_planning.py`, `calc_planning_scale.py`, `debug_saturation.py` | 01 · The Research Agent That Never Stopped Searching (19.1) |
| `calc_report.py`, `debug_checker.py` | 03 · The Report That Disagreed With Itself (19.5) |
| `anchors.py`, `calc_citations.py`, `debug_ocr.py` | 04 · The Citation Said Page 12 (19.6) |

Run any of them with `python3 <file>`; output matches `out/<name>.txt`.

## Building the PDF

```
cd ../build
python3 build_v2.py        # full book -> ../Ch19_Light_Scenarios_v2.pdf
python3 build_v2.py 3      # one scenario only -> /tmp/ch19_test.pdf
```
