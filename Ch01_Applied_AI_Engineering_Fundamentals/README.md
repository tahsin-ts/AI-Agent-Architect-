# Chapter 1 · Standard scenarios v2 · code

Everything the v2 PDF (`../Ch01_Standard_Scenarios_v2.pdf`) quotes is produced by the code here.
Python 3.10+ (standard library only), SQLite 3, TypeScript 5 + Node 22. Models are mocked or simulated; no network calls.

## Coding scenarios
| Folder | Scenario | Run the tests |
|---|---|---|
| `s02/` | 02 · The $20,000-a-Month Classifier for Six Labels | `cd s02 && python3 test_v2.py && python3 test_prod.py` (19 + 13) |
| `s02/ts/` | 02 · webhook client in TypeScript | `cd s02/ts && npx tsc -p . && node dist/webhook.test.js` (10) |
| `s04/` | 04 · Twenty Out of Twenty on the Demo | `cd s04 && python3 test_v2.py && python3 test_prod.py` (16 + 10) |
| `s04/ts/` | 04 · review client in TypeScript | `cd s04/ts && npx tsc -p . && node dist/review.test.js` (10) |

Each folder also has the scripts behind every listing, dry run and output box (`dryrun.py`, `debug_*.py`,
`scale_calc.py`, `compare_*.py`); their outputs are saved in `out/`.

## Case studies and trade-offs (worked numbers)
`calc/` holds one numbers script and one seeded debugging simulation per scenario. Run any of them with
`python3 calc/<name>.py`; the saved output is in `calc/out/<name>.txt`, which the build reads.

| Scenario | Numbers | Debugging exercise |
|---|---|---|
| 01 · Twelve Ideas, One Quarter | `calc_ideas.py` | `debug_summaries.py` |
| 03 · The Inspector With No Signal | `calc_inspector.py` | `debug_assets.py` |
| 05 · Two Million Listings, Three Ways to Translate | `calc_translate.py` | `debug_translate.py` |
| 06 · The Pilot Everyone Loved and Nobody Shipped | `calc_pilot.py` | `debug_tariff.py` |

Numbers are tagged in the book: [A] assumed, [D] derived, [S] simulated, [M] measured.

## Rebuilding the PDF
`cd ../build && python3 build01_v2.py` (all six) or `python3 build01_v2.py s3 s6` (a subset, written to /tmp).
Code host for the book's code links is still a placeholder.
