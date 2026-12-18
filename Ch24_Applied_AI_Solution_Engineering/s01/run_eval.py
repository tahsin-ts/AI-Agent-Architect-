# The shipped POC, scored three ways: on its demo set, on the eval
# set (weighted to one week) and on the real pilot week (week 12).
from collections import Counter
from data import load_db, demo_fifty, HANDLE
from evalset import build
from mock_model import classify
import metrics

POC_AUTO = {"order_status", "return_refund", "delivery_change",
            "invoice_query"}


def weights(db, rows):
    inbox = dict(db.execute(
        "SELECT intent, COUNT(*) / 12.0 FROM emails GROUP BY intent"))
    n = Counter(r["intent"] for r in rows)
    return [inbox[r["intent"]] / n[r["intent"]] for r in rows]


def show(name, rows, w):
    preds = [classify(r["body"])[0] for r in rows]
    acc = sum(p == r["intent"] for p, r in zip(preds, rows)) / len(rows)
    auto = [p in POC_AUTO for p in preds]
    rep = metrics.report(rows, preds, auto, w, HANDLE)
    print(f"== POC on {name}: accuracy {acc:.1%}")
    print(f"  auto-sent {rep['sent']:.0f}/week, wrong "
          f"{rep['wrong']:.0f}, hours saved {rep['hours']:.0f}")
    for req, kind, ok in metrics.verdict(rep):
        print(f"  {'PASS' if ok else 'FAIL'} {kind:<12} {req}")
    return rep


if __name__ == "__main__":
    db = load_db()
    show("demo 50 (x42 = one week)", demo_fifty(), [42.0] * 50)
    ev = build(db)
    show("eval set (weighted to one week)", ev, weights(db, ev))
    keys = "id body intent code multi fwd attach lang safety".split()
    wk = [dict(zip(keys, r)) for r in db.execute(
        f"SELECT {','.join(keys)} FROM emails WHERE week = 12")]
    show("pilot week 12 (2,100 real emails)", wk, [1.0] * len(wk))
