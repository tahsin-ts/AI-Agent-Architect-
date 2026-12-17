# Chapter 18 · Scenario 02 · The Click That Ticked the Wrong Load
Python 3.11 + Pillow; TypeScript 5 on Node 22. No model runs: `mock_vision.py` answers with a
seeded pixel error. `screen.py` draws an invented app on four display setups.

    python3 run_eval.py      # Q1-Q3 mapping, marks, verified click -> out/run_eval.txt
    python3 incidents.py     # Q5 production click                  -> out/incidents.txt
    python3 debug_ratio.py   # 5.6 debugging                         -> out/debug_ratio.txt
    python3 compare_alt.py   # 5.7 zoom alternative                  -> out/compare_alt.txt
    python3 sim.py           # step 7 week (slow, ~6 min)            -> out/sim.txt
    python3 perf.py; python3 scale_calc.py
    python3 test_s02.py      # 10 checks
    cd ts && tsc -p . && node dist/demo.js && node dist/toolserver.test.js   # Q6, 7 checks
