# Step 5.7: the guarded text-to-SQL loop (Q2-Q4) against the semantic-layer compiler (Q6), and a
# router that tries the compiler first. Same 8 questions, same warehouse, mock models for both.
import sqlite3, time
from agent import answer
from eval import same
from guard import DB, run_guarded
from intents import INTENTS
from metric_api import compile_query, NotCovered
from mock_model import ScriptedModel
from questions import EVAL

db = sqlite3.connect(DB)
def loop(qid):
    q, gold, cands = EVAL[qid]
    res = answer(q, ScriptedModel(cands), db=db)
    return res["rows"], res["attempts"], res["attempts"], res["badge"] or "withheld"
def compiler(qid):
    try:
        sql = compile_query(**INTENTS[qid])
    except NotCovered as e:
        return None, 1, 0, "not covered"
    return run_guarded(sql)[1], 1, 1, "reconciled"
def router(qid):
    rows, calls, runs, tag = compiler(qid)
    if tag != "not covered":
        return rows, calls, runs, tag
    rows, c2, r2, tag = loop(qid)
    return rows, calls + c2, runs + r2, tag + " (via loop)"

print(f"{'id':<4}{'text-to-SQL loop':<26}{'compiler only':<22}{'router: compiler, then loop':<30}")
tot = {}
for qid in EVAL:
    gold = db.execute(EVAL[qid][1]).fetchall()
    cells = []
    for name, fn in (("loop", loop), ("compiler", compiler), ("router", router)):
        t = time.perf_counter(); rows, calls, runs, tag = fn(qid); ms = 1000 * (time.perf_counter() - t)
        ok = same(rows, gold)
        s = tot.setdefault(name, [0, 0, 0, 0.0, 0])
        s[0] += ok; s[1] += calls; s[2] += runs; s[3] += ms; s[4] += rows is None
        cells.append(f"{'ok' if ok else ('--' if rows is None else 'WRONG')} {tag}")
    print(f"{qid:<4}{cells[0]:<26}{cells[1]:<22}{cells[2]:<30}")
print()
print(f"{'design':<12}{'correct':>8}{'no answer':>11}{'model calls':>13}{'SQL runs':>10}{'ms per q [M]':>14}")
for name, (ok, calls, runs, ms, none) in tot.items():
    print(f"{name:<12}{ok:>6}/8{none:>11}{calls:>13}{runs:>10}{ms / 8:>14.1f}")
