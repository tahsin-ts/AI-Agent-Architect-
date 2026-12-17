# 8 checks for the semantic-layer compiler (the Step 5.7 alternative). Run: python3 test_metric_api.py
import sqlite3
from guard import DB, run_guarded
from eval import same
from intents import INTENTS, P3
from metric_api import compile_query, NotCovered
from questions import EVAL

db = sqlite3.connect(DB)
def matches(qid):
    return same(run_guarded(compile_query(**INTENTS[qid]))[1], db.execute(EVAL[qid][1]).fetchall())
def refuses(msg, **kw):
    try: compile_query(**kw); return False
    except NotCovered as e: return msg in str(e)
def control():
    return db.execute("SELECT ROUND(SUM(amount), 2) FROM orders WHERE status = 'completed' "
                      "AND order_date BETWEEN ? AND ?", P3).fetchone()[0]
def total_reconciles():
    rows = run_guarded(compile_query(["revenue", "units"], ["region"], P3))[1]
    return round(sum(r[1] for r in rows), 2) == control()
def bad_period():
    try: compile_query(["revenue"], [], ("2026-07-01' OR 1=1 --", "2026-09-30")); return False
    except ValueError: return True

TESTS = {
 "Q1 revenue and units by region":  lambda: matches("Q1"),
 "Q4 revenue by month":             lambda: matches("Q4"),
 "Q7 revenue by region and month":  lambda: matches("Q7"),
 "Q8 top 5 SKUs by units":          lambda: matches("Q8"),
 "two grains still reconcile":      total_reconciles,
 "revenue by sku is refused":       lambda: refuses("cannot be split by sku", metrics=["revenue"],
                                                    by=["sku"], period=P3),
 "unknown metric is refused":       lambda: refuses("no definition", metrics=["promo_share"],
                                                    by=["region"], period=P3),
 "period must be dates":            bad_period,
}
if __name__ == "__main__":
    passed = 0
    for name, fn in TESTS.items():
        try: ok = bool(fn())
        except Exception as e: ok = False; print("   ", type(e).__name__, e)
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"{passed}/{len(TESTS)} passed")
