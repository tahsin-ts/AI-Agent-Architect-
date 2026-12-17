# Chapter 88 · Calculations for Scenarios 03 to 06

Scenarios 3 to 6 are design, debugging, security and trade-off rounds, so
they have no code listings. Every number they quote comes from these
scripts. Labels: [A] assumed, [D] derived, [S] simulated with a fixed seed.

| File | Scenario |
|---|---|
| s03_calc.py | 3: capacity with agents, defects through gates, canary waves, recovery time, error budget, night soak debug, scaling |
| s04_calc.py | 4: heal replay, healing policies over a year, visual checks, triage, scaling |
| s05_calc.py | 5: 500 injection cases against five defence layers, approvals, sessions, diff policy debug, layer ablation |
| s06_calc.py | 6: API vs DOM vs screenshot per month, multi-step success, locators, sessions, wrong-listing debug, scaling, 10x browser cost |
| test_calc.py | 11 checks on the quoted numbers |

Run: `./run_all.sh` (Python 3.10+, pytest). Outputs land in out/.
