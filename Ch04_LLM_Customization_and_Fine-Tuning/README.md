# Chapter 4 · Standard scenarios v2 · code

Everything the v2 PDF (`../Ch04_Standard_Scenarios_v2.pdf`) quotes is produced by the code here.
Python 3.10+ with NumPy, SQLite 3, TypeScript 5 + Node 22. No language model runs and nothing calls a
network API: small NumPy stand-ins, seeded synthetic data and mocks with stated error rates. Sizes and
costs for real 8B models are arithmetic from their shapes.

## Coding scenarios
| Folder | Scenario | Run the tests |
|---|---|---|
| `s02/` | 02 · The Router That Scored 88% and Shipped at 70% | `cd s02 && python3 test_v2.py && python3 test_prod.py` (15 + 10) |
| `s02/ts/` | 02 · upload check for chat-format JSONL | `cd s02/ts && tsc -p . && node dist/validate.test.js` (10) |
| `s04/` | 04 · Forty Tenants, Forty 16 GB Copies | `cd s04 && python3 test_v2.py && python3 test_prod.py` (13 + 10) |
| `s04/ts/` | 04 · gateway: signed tenant, canary, rendezvous hashing | `cd s04/ts && tsc -p . && node dist/gateway.test.js` (10) |

Each folder also has the scripts behind every listing, dry run and output box (`dryrun.py`, `incidents.py`,
`debug_*.py`, `compare_designs.py`, `perf.py`, `scale_calc.py`, ...); their outputs are saved in `out/`, which
the build reads. Run the TypeScript demos from inside `ts/` (`node dist/demo.js`), because they read files by
relative path.

## Concept and trade-off scenarios (worked numbers)
`calc/` holds one numbers script and one seeded debugging simulation per scenario. Run any of them with
`python3 calc/<name>.py`; the saved output is in `calc/out/<name>.txt`.

| Scenario | Numbers | Debugging exercise |
|---|---|---|
| 01 · Just Fine-Tune It on the Policy Manual | `calc_policy.py` | `debug_rules.py` |
| 03 · The Fine-Tune That Wrote the Customer’s Next Message | `calc_mask.py`, `mask.py` | `debug_truncation.py` |
| 05 · What DPO Actually Pushes On | `calc_dpo.py`, `dpo.py` | `debug_dpo_length.py` |
| 06 · Plus Six on Routing, Minus Eleven on Everything Else | `calc_release.py` | `debug_rollback.py` |

Numbers are tagged in the book: [A] assumed, [D] derived, [S] simulated, [M] measured.

## Rebuilding the PDF
`cd ../build && python3 build04_v2.py` (all six) or `python3 build04_v2.py s2 s4` (a subset, written to /tmp).
The code host for the book's code links is still a placeholder.
