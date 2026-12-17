# 12 checks for the SQL fix, the guard, the validator and the agent loop. Run: python3 test_agent.py
import sqlite3
from guard import run_guarded, Blocked, DB
from validate import validate
from agent import answer, badge
from mock_model import ScriptedModel
from questions import ITEMS_FANOUT, ITEMS_OK, MONTH, REG_MONTH, Q3, P3

REV = {"metric": "revenue", "column": "revenue", "period": P3}
def blocked(sql, **kw):
    try: run_guarded(sql, **kw); return None
    except Blocked as e: return str(e)
def check(sql, contract=REV):
    cols, rows = run_guarded(sql); return validate(cols, rows, contract, sql)

RUNAWAY = "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM n) SELECT MAX(x) FROM n"
RATE = {"metric": "refund_rate", "column": "refund_rate"}
db = sqlite3.connect(DB)
CONTROL = db.execute("SELECT ROUND(SUM(amount), 2) FROM orders WHERE status = 'completed' "
                     "AND order_date BETWEEN ? AND ?", P3).fetchone()[0]

def q1_fixed_total():
    rows = {r[0]: r for r in db.execute(open("q1_revenue.sql").read())}
    return rows["TOTAL"][2] == CONTROL and rows["TOTAL"][1] > 2.9 * CONTROL

TESTS = {
 "Q1 fixed column equals control":  q1_fixed_total,
 "guard blocks writes":             lambda: blocked("DELETE FROM orders") == "not authorized",
 "guard blocks PII columns":        lambda: "email" in blocked("SELECT email FROM customers LIMIT 1"),
 "guard caps rows":                 lambda: "1000 rows" in blocked("SELECT id FROM orders"),
 "guard stops runaway SQL":         lambda: blocked(RUNAWAY, max_seconds=0.2) == "interrupted",
 "guard allows one statement":      lambda: "one statement" in blocked("SELECT 1; DROP TABLE orders"),
 "fan-out is caught with a hint":   lambda: "x2.97" in check(ITEMS_FANOUT)[0]
                                            and "order_items" in check(ITEMS_FANOUT)[1],
 "correct SQL passes":              lambda: check(ITEMS_OK) == [],
 "missing status filter":           lambda: "completed" in check(MONTH(Q3))[1],
 "missing month":                   lambda: "rows missing" in check(REG_MONTH("< '2026-09-01'"))[1],
 "badges follow the contract":      lambda: (badge(REV), badge(RATE), badge({"metric": None}))
                                            == ("reconciled", "checked", "unverified"),
 "withheld after 3 failures":       lambda: answer("q", ScriptedModel([(ITEMS_FANOUT, REV)]))["status"]
                                            == "withheld",
}
if __name__ == "__main__":
    passed = 0
    for name, fn in TESTS.items():
        try: ok = bool(fn())
        except Exception as e: ok = False; print("   ", type(e).__name__, e)
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"{passed}/{len(TESTS)} passed")
