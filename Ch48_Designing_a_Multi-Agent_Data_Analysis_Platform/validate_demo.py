# Runs the validator on the shipped Q3 revenue query and on the fixed one.
from guard import run_guarded
from questions import ITEMS_FANOUT, ITEMS_OK, MONTH, REG_MONTH, Q3, REV
from validate import validate
for name, sql in [("shipped (joins order_items)", ITEMS_FANOUT), ("fixed (items rolled up)", ITEMS_OK),
                  ("no status filter", MONTH(Q3)), ("period ends 1 Sep", REG_MONTH("< '2026-09-01'"))]:
    cols, rows = run_guarded(sql)
    probs = validate(cols, rows, REV(), sql)
    print(f"{name:<29}", "PASS" if not probs else "FAIL")
    for p in probs: print("   -", p)
