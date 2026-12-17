# [M] timings on the build machine (SQLite, mock model): what the checks and guards cost per
# question, so Step 8 can say how much of an answer's time is ours. Run: python3 perf.py
import random, sqlite3, statistics as st, time
from guard import DB, run_guarded
from validate import validate
from scope import connect_as, run_scoped
from metric_api import compile_query
from mock_api import ModelAPI, FakeClock
from prod_agent import Desk
from questions import EVAL, ITEMS_OK, ITEMS_FANOUT, P3

REV = {"metric": "revenue", "column": "revenue", "period": P3}
db = sqlite3.connect(DB)
def ms(fn, n=50):
    out = []
    for _ in range(n):
        t = time.perf_counter(); fn(); out.append(1000 * (time.perf_counter() - t))
    out.sort()
    return st.median(out), out[int(0.95 * len(out)) - 1]

cols, rows = run_guarded(ITEMS_OK)
NADIA = {"id": "u-nadia", "region": "North"}
g, t, _ = connect_as(NADIA)
def ask_fresh():
    Desk(ModelAPI(), clock=FakeClock(), rng=random.Random(7), log=lambda *a: None).ask(NADIA, EVAL["Q1"][0])
d = Desk(ModelAPI(), clock=FakeClock(), log=lambda *a: None); d.ask(NADIA, EVAL["Q1"][0])
d.buckets.clear()
def ask_hit():
    d.buckets.clear(); d.ask(NADIA, EVAL["Q1"][0])
cases = [
 ("guarded run of the fixed Q1 SQL", lambda: run_guarded(ITEMS_OK)),
 ("same SQL, no guard (plain connection)", lambda: db.execute(ITEMS_OK).fetchall()),
 ("validate (control total + checks)", lambda: validate(cols, rows, REV, ITEMS_OK, db)),
 ("validate a fan-out answer (with hints)", lambda: validate(*run_guarded(ITEMS_FANOUT), REV, ITEMS_FANOUT, db)),
 ("connect_as: open scope (2 conns, 8 views)", lambda: connect_as(NADIA)),
 ("Q1 in Nadia's scope (views)", lambda: run_scoped(g, ITEMS_OK)),
 ("compile_query for Q1", lambda: compile_query(["revenue", "units"], ["region"], P3)),
 ("Desk.ask, cache miss (2 tries, mock model)", ask_fresh),
 ("Desk.ask, cache hit", ask_hit),
]
print(f"{'step':<44}{'p50 ms':>8}{'p95 ms':>8}   [M], 50 runs each")
for name, fn in cases:
    p50, p95 = ms(fn)
    print(f"{name:<44}{p50:>8.2f}{p95:>8.2f}")
