# Step 5.4 runner: load the logs, the golden set and two dataset
# versions into SQLite (schema.sql), then run queries.sql.
# v1 = the team's raw random split; v2 = the cleaned, audited data.
import hashlib, os, random, re, sqlite3
from data import logs, golden
from clean import dedup, skeleton
from split import decontaminate, group_split
from audit import relabel

HERE = os.path.dirname(os.path.abspath(__file__))
h = lambda t: hashlib.sha1(skeleton(t).encode()).hexdigest()[:16]

def queries():
    with open(os.path.join(HERE, "queries.sql")) as fh: text = fh.read()
    return {m.group(1): m.group(2).strip().rstrip(";") for m in
            re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", text, re.S)}

def add_set(db, name, split, rows, ver=None):
    ids = sorted(r["id"] for r in rows); ver = ver or {}
    man = hashlib.sha1(",".join(map(str, ids)).encode()).hexdigest()
    cur = db.execute("INSERT INTO datasets (name, split, manifest) VALUES (?,?,?)", (name, split, man))
    db.executemany("INSERT INTO dataset_rows VALUES (?,?,?)", [(cur.lastrowid, i, ver.get(i, 1)) for i in ids])
    return cur.lastrowid

def build(path=":memory:"):
    db = sqlite3.connect(path); db.execute("PRAGMA foreign_keys = ON")
    with open(os.path.join(HERE, "schema.sql")) as fh: db.executescript(fh.read())
    L = logs(); G = golden(L)
    for i, r in enumerate(L):
        r["id"] = i
        src = "api" if r["customer"].startswith("API") else "chat"
        db.execute("INSERT INTO examples VALUES (?,?,?,?,?)", (i, r["customer"], src, r["text"], h(r["text"])))
        db.execute("INSERT INTO labels VALUES (?,?,?,1)", (i, r["tool"], "old_router"))
    db.executemany("INSERT INTO eval_items (eval_set, text_hash) VALUES ('golden', ?)", [(h(g["text"]),) for g in G])
    rows = L[:]; random.Random(1).shuffle(rows); cut = int(len(rows) * 0.9)
    ids = {"v1_train": add_set(db, "v1_train", "train", rows[:cut]), "v1_dev": add_set(db, "v1_dev", "dev", rows[cut:])}
    clean = dedup(L)
    clean, _ = decontaminate(clean, G)
    before = {r["id"]: r["tool"] for r in clean}
    relabel(clean, lambda r: r["true"])
    for r in clean:
        if r["tool"] != before[r["id"]]:
            db.execute("INSERT INTO labels VALUES (?,?,?,2)", (r["id"], r["tool"], "review"))
    ver = {r["id"]: 2 if r["tool"] != before[r["id"]] else 1 for r in clean}
    tr, dev = group_split(clean)
    ids["v2_train"] = add_set(db, "v2_train", "train", tr, ver)
    ids["v2_dev"] = add_set(db, "v2_dev", "dev", dev, ver)
    db.commit()
    return db, ids

if __name__ == "__main__":
    db, ids = build()
    q = queries()
    n = lambda s: db.execute(s).fetchone()[0]
    print(f"examples {n('SELECT COUNT(*) FROM examples')}, label rows {n('SELECT COUNT(*) FROM labels')}, "
          f"eval items {n('SELECT COUNT(*) FROM eval_items')}, datasets {n('SELECT COUNT(*) FROM datasets')}")
    print("-- label_source_mix (dataset, source, rows, pct)")
    for row in db.execute(q["label_source_mix"]): print("  ", row)
    print("-- contamination (train set, eval set, rows)")
    for row in db.execute(q["contamination"]): print("  ", row)
    for v in ("v1", "v2"):
        c = db.execute(q["customers_in_both"], {"train": ids[v + "_train"], "dev": ids[v + "_dev"]}).fetchone()[0]
        print(f"-- customers_in_both {v}: {c}")
    print("-- version_diff v1_train -> v2_train (added, removed, relabelled):",
          db.execute(q["version_diff"], {"old": ids["v1_train"], "new": ids["v2_train"]}).fetchone())
    ex = db.execute(q["training_export"], {"train": ids["v2_train"]}).fetchall()
    print(f"-- training_export v2: {len(ex)} rows; first: {ex[0][2]} | {ex[0][1][:50]}")
    try:
        db.execute("INSERT INTO labels VALUES (1, 'Refund_Status', 'review', 9)")
    except sqlite3.IntegrityError as e:
        print("-- a label outside the six:", str(e).split(":")[0])
    try:
        add_set(db, "v2_train_again", "train", [{"id": i} for i, in db.execute(
            "SELECT example_id FROM dataset_rows WHERE dataset_id=?", (ids["v2_train"],))])
    except sqlite3.IntegrityError as e:
        print("-- the same row list loaded twice:", str(e).split(":")[0])
