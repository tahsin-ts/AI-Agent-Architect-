# Step 5.4 runner: store the gold file as first typed (three mistakes, invoices.with_typos) and one run
# per model, then the saved queries (queries.sql). The models are mocks (models.py).
import os, re, sqlite3
from invoices import EVAL, with_typos
from models import MODELS, extract
from score import amount, date, vendor, FIELDS

HERE = os.path.dirname(os.path.abspath(__file__))
NORM = {"vendor": vendor, "number": str.upper, "date": date, "currency": str.upper,
        "total": lambda s: None if amount(s) is None else str(amount(s))}

def queries():
    text = open(os.path.join(HERE, "queries.sql")).read()
    return {m[1]: m[2].strip().rstrip(";") for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", text, re.S)}

def build(gold_docs=None, runs=("A", "B", "C"), prompt="p3"):
    db = sqlite3.connect(":memory:")
    db.executescript(open(os.path.join(HERE, "schema.sql")).read())
    gold_docs = gold_docs or with_typos(EVAL)
    for d in gold_docs:
        db.execute("INSERT INTO docs VALUES (?,?)", (d["id"], d["slice"]))
        g = d["gold"]
        for f in FIELDS:
            v = vendor(g[f]) if f == "vendor" else str(g[f])
            db.execute("INSERT INTO gold VALUES (?,?,?)", (d["id"], f, v))
    for i, m in enumerate(runs, 1):
        db.execute("INSERT INTO runs VALUES (?,?,?,?)", (i, m, prompt, f"2026-12-0{i}"))
        for d in EVAL:
            p = extract(m, d)
            db.executemany("INSERT INTO results VALUES (?,?,?,?)",
                           [(i, d["id"], f, NORM[f](p[f])) for f in FIELDS])
    db.commit()
    return db

if __name__ == "__main__":
    db, q = build(), queries()
    print("runs:", db.execute("SELECT run_id, model FROM runs").fetchall(),
          "result rows", db.execute("SELECT COUNT(*) FROM results").fetchone()[0])
    print("-- slice_accuracy, run 2 (B), gold as first typed")
    for r in db.execute(q["slice_accuracy"], {"run": 2}): print("  ", r)
    print("-- release_gate, old run 2 (B), new run 3 (C)")
    for r in db.execute(q["release_gate"], {"old": 2, "new": 3}): print("  ", r)
    print("-- suspect_gold, prompt p3 (all three runs)")
    sus = db.execute(q["suspect_gold"], {"prompt": "p3"}).fetchall()
    for r in sus: print("  ", r)
    print("-- what each model said where the gold was typed wrong (INV8003, INV8057, INV8211)")
    for doc, f in [("INV8003", "number"), ("INV8057", "date"), ("INV8211", "vendor")]:
        said = db.execute("SELECT run_id, predicted FROM results WHERE doc_id=? AND field=?", (doc, f)).fetchall()
        g = db.execute("SELECT value FROM gold WHERE doc_id=? AND field=?", (doc, f)).fetchone()[0]
        print(f"   {doc} {f}: gold {g!r}; " + ", ".join(f"{'ABC'[r - 1]} {v!r}" for r, v in said))
    fixed = build(EVAL)
    print("-- release_gate again with the gold corrected")
    for r in fixed.execute(q["release_gate"], {"old": 2, "new": 3}): print("  ", r)
    a = db.execute("SELECT pct FROM (" + q["slice_accuracy"] + ")", {"run": 2}).fetchall()
    b = fixed.execute("SELECT pct FROM (" + q["slice_accuracy"] + ")", {"run": 2}).fetchall()
    print(f"after correcting the three typed values, B by type:", [x[0] for x in a], "->", [x[0] for x in b])
