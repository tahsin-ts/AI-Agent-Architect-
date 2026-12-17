# Runs the 5.6 investigation on the lineage database from store.py.
from store import build
from data import logs, golden, production
from tinymodel import Router
from debug_labels import export_buggy, export_fixed, label_gate

db, ids = build()
L = logs(); G = golden(L); P = production()
true = {i: r["true"] for i, r in enumerate(L)}
for name, f in [("BUGGY export (dict over newest-first rows)", export_buggy),
                ("FIXED export (current_label view)", export_fixed)]:
    tr = f(db, ids["v2_train"]); dv = f(db, ids["v2_dev"])
    rows = [{"text": t, "tool": tool} for t, tool in tr.values()]
    dev = [{"text": t, "tool": tool} for t, tool in dv.values()]
    m = Router().fit(rows)
    wrong = sum(tool != true[e] for e, (_, tool) in tr.items())
    n, bad = label_gate(db, ids["v2_train"], tr)
    print(name)
    print(f"   train {len(rows)} rows; labels that differ from the truth {wrong} ({wrong / len(rows):.1%})")
    print(f"   gate: {n} reviewed rows, {bad} exported with a stale label -> {'STOP' if bad else 'pass'}")
    print(f"   dev (scored on exported labels) {m.accuracy(dev):.1%}  golden {m.accuracy(G):.1%}  "
          f"production {m.accuracy(P):.1%}")
