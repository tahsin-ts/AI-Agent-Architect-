# Chapter 5 · Standard scenarios v2 · code

Everything the v2 PDF (`../Ch05_Standard_Scenarios_v2.pdf`) quotes is produced by the code here.
Python 3.10+ (standard library), SQLite 3, TypeScript 5 + Node 22. No language model runs and nothing calls a
network API: providers and models are mocks with stated latencies and error rates, and traffic is seeded.

## Coding scenarios
| Folder | Scenario | Run the tests |
|---|---|---|
| `s02/` | 02 · The Provider Outage That Took Down Four Features | `cd s02 && python3 test_v2.py && python3 test_prod.py` (21 + 12) |
| `s02/ts/` | 02 · the support panel's client | `cd s02/ts && tsc -p . && node dist/client.test.js` (10) |
| `s04/` | 04 · The Answer That Took Seven Seconds to Start | `cd s04 && python3 test_v2.py` (15) |
| `s04/ts/` | 04 · the planner page's SSE reader | `cd s04/ts && tsc -p . && node dist/sse_client.test.js` (10) |

Each folder also has the scripts behind every listing, dry run and output box (`dryrun.py`, `incidents.py`,
`debug_*.py`, `compare_designs.py`, `perf.py`, `scale_calc.py`, ...); their outputs are saved in `out/`, which
the build reads. Run the TypeScript demos from inside `ts/` (`node dist/demo.js`).

## Design and trade-off scenarios (worked numbers)
`calc/` holds the numbers script and the seeded debugging simulation for each scenario. Run any of them with
`python3 calc/<name>.py`; the saved output is in `calc/out/<name>.txt`.

| Scenario | Numbers | Debugging exercise |
|---|---|---|
| 01 · The Trip Planner That Forgot Every Conversation | `calc_state.py`, `sim_state.py` | `debug_guest.py` |
| 03 · The Model Bill That Tripled in a Quarter | `calc_tiers.py` | `debug_selfcheck.py` |
| 05 · The AI Assistant Nobody Opened | `calc_integration.py` | `debug_events.py` |
| 06 · The Prompt Edit That Broke Friday's Invoices | `calc_lifecycle.py` | `debug_alias.py` |

Numbers are tagged in the book: [A] assumed, [D] derived, [S] simulated, [M] measured.

## Rebuilding the PDF
`cd ../build && python3 build05_v2.py` (all six) or `python3 build05_v2.py s2 s4` (a subset, written to /tmp).
The old v1 build (`build05.py`, `s1.py`..`s6.py`) and `../code/` are untouched.
The code host for the book's code links is still a placeholder.
