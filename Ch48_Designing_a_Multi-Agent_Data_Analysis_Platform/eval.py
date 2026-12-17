# Step 7 replay: the 8-question eval set, as it shipped (first SQL run as-is, no checks) and
# through the Q2-Q4 guard, validator and loop. The model is the scripted MOCK (mock_model.py).
import sqlite3, textwrap
from guard import DB
from agent import answer
from mock_model import ScriptedModel
from questions import EVAL

def same(a, b):
    norm = lambda rows: sorted(tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows)
    return a is not None and norm(a) == norm(b)

if __name__ == "__main__":
    db = sqlite3.connect(DB)
    before = after = leaks = 0; checks, retries, calls, shown_wrong = [], [], 0, 0
    print(f"{'id':<4}{'shipped (first SQL as-is)':<27}{'v2 (guard + validator + loop)':<36}")
    for qid, (question, gold, candidates) in EVAL.items():
        truth = db.execute(gold).fetchall()
        first = db.execute(candidates[0][0])
        leak = any(d[0] == "email" for d in first.description)
        b_ok = same(first.fetchall(), truth)
        model = ScriptedModel(candidates)
        res = answer(question, model, db=db)
        a_ok = same(res["rows"], truth)
        before += b_ok; after += a_ok; leaks += leak; calls += res["attempts"]
        shown_wrong += (res["rows"] is not None and not a_ok and res["badge"] != "unverified")
        checks.append(res["check_s"] / res["attempts"])
        b_txt = "correct" if b_ok else ("WRONG + PII LEAK" if leak else "WRONG")
        n = res["attempts"]
        tag = res["badge"] or "withheld"
        a_txt = f"{'correct' if a_ok else 'WRONG'}, {n} {'try' if n == 1 else 'tries'}, {tag}"
        print(f"{qid:<4}{b_txt:<27}{a_txt:<36}")
        if len(model.prompts) > 1:
            retries.append(f"{qid}: " + model.prompts[1].split("failed: ")[1])
    print(f"\ncorrect before {before}/8, after {after}/8; PII leaks before {leaks}, after 0")
    print(f"wrong answers shown as checked: {shown_wrong}; model calls {calls} ({calls / 8:.2f} per question)")
    print(f"guard + validation per attempt: {1000 * sum(checks) / len(checks):.1f} ms on average [M]")
    print("\nFeedback the model received before its second try:")
    for r in retries:
        print(textwrap.fill(r, 96, initial_indent="  ", subsequent_indent="      "))
