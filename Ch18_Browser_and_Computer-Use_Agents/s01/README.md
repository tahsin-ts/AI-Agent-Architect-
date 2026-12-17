# Chapter 18 · Scenario 01 · The Redesign That Cancelled a Pickup
Python 3.11, standard library only. No browser or model runs: `minibrowser.py` is a small simulated
browser with a virtual clock; every page is in `pages.py`.

    python3 snapshot.py      # Q1 page model        -> out/snapshot.txt
    python3 run_eval.py      # Q2 grounded agent    -> out/run_eval.txt
    python3 incidents.py     # Q4 production agent  -> out/incidents.txt
    python3 debug_toast.py   # 5.6 debugging        -> out/debug_toast.txt
    python3 heal_bot.py      # 5.7 alternative
    python3 sim.py           # step 7 week          -> out/sim.txt, out/week.json
    python3 store.py         # Q3 SQL               -> out/sql.txt
    python3 perf.py; python3 scale_calc.py
    python3 test_s01.py      # 16 checks
