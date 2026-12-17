# Step 5.4 runner: load two weeks of notes (4,000 from the 40 carriers, 600 from C41 in week 2; same
# generator as notes.py, new seeds) into SQLite (schema.sql), label them with the cascade,
# record what the teams did, then run the saved queries (queries.sql). Writes kestrel.db.
import os, random, re, sqlite3
from notes import TRAIN, CARRIERS, NEW, make, tag
from classic import NaiveBayes
from cascade import route
import mock_llm

HERE = os.path.dirname(os.path.abspath(__file__))
TEAM = {"DAMAGED": "claims", "ADDRESS": "address", "CUSTOMS": "brokerage", "WEATHER": "delays",
        "REFUSED": "returns", "OTHER": "operations"}

def queries():
    text = open(os.path.join(HERE, "queries.sql")).read()
    return {m.group(1): m.group(2).strip().rstrip(";")
            for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", text, re.S)}

def build(path=":memory:", seed=5):
    db = sqlite3.connect(path)
    db.executescript(open(os.path.join(HERE, "schema.sql")).read())
    db.executemany("INSERT INTO carriers VALUES (?,?,?)",
                   [(c, f"Carrier {c}", "2024-01-01") for c in CARRIERS] + [(NEW, "Ridgeway Freight", "2026-11-09")])
    r = random.Random(seed); nb = NaiveBayes().fit(TRAIN)
    week = tag(make(4000, 21, test=True), 31, CARRIERS, 300000)
    c41 = tag(make(600, 23, drift=True), 33, [NEW], 400000)
    rows = [(n, 2 + r.randrange(14)) for n in week] + [(n, 9 + r.randrange(7)) for n in c41]
    for n, day in rows:
        when = f"2026-11-{day:02d} {r.randrange(6, 20):02d}:{r.randrange(60):02d}"
        db.execute("INSERT INTO notes VALUES (?,?,?,?)", (n["id"], n["carrier"], when, n["text"]))
        lab, who, conf = route(n, nb)
        cost = mock_llm.cost(n) if who == "llm" else 0.0
        db.execute("INSERT INTO labels VALUES (?,?,?,?,?,?,?)",
                   (n["id"], "nb-1103+p7", lab, who, who, round(conf, 4), cost))
        if lab != n["label"] or r.random() < 0.5:   # a wrong label is always re-routed; half confirmed
            db.execute("INSERT INTO actions VALUES (?,?,?,?)", (n["id"], TEAM[n["label"]], n["label"], when))
    db.commit()
    return db

if __name__ == "__main__":
    db = build(":memory:")
    q = queries()
    print("notes", db.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
          "labels", db.execute("SELECT COUNT(*) FROM labels").fetchone()[0],
          "actions", db.execute("SELECT COUNT(*) FROM actions").fetchone()[0])
    a, ch = db.execute("SELECT COUNT(*), SUM(a.final <> l.label) FROM actions a JOIN labels l USING (note_id)").fetchone()
    print(f"all carriers: {a} acted on, {ch} changed by a team ({ch / a:.1%}; wrong labels are always changed)")
    print("-- override_by_carrier (carrier, week, acted, changed, pct)")
    for row in db.execute(q["override_by_carrier"]): print("  ", row)
    print("-- llm_spend_by_carrier (carrier, notes, llm_pct, usd)")
    for row in db.execute(q["llm_spend_by_carrier"]): print("  ", row)
    ts = db.execute(q["training_set"]).fetchall()
    by = {}
    for _, _, _, t in ts: by[t] = by.get(t, 0) + 1
    print(f"-- training_set: {len(ts)} rows", dict(sorted(by.items())))
    try:
        db.execute("INSERT INTO labels VALUES ('N100000','x','Damaged.','llm','llm',NULL,0)")
    except sqlite3.IntegrityError as e:
        print("-- a label outside the six:", str(e).split(":")[0])
