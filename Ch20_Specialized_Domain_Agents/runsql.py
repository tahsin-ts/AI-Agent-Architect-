# Support: run every statement of a .sql file against SQLite and print psql-style tables.
import sqlite3, sys

def show(cur):
    cols = [c[0] for c in cur.description]
    rows = [["" if v is None else str(v) for v in r] for r in cur.fetchall()]
    w = [max(len(c), *(len(r[i]) for r in rows)) for i, c in enumerate(cols)]
    num = [all(r[i] == "" or r[i].replace(".", "").replace("-", "").isdigit() for r in rows) for i in range(len(cols))]
    print(" " + " | ".join(c.center(w[i]) for i, c in enumerate(cols)))
    print("-" + "-+-".join("-" * x for x in w) + "-")
    for r in rows:
        print(" " + " | ".join(v.rjust(w[i]) if num[i] else v.ljust(w[i]) for i, v in enumerate(r)))

db = sqlite3.connect(sys.argv[1])
parts = [p for p in open(sys.argv[2]).read().split(";") if p.strip() and
         any(l.strip() and not l.strip().startswith("--") for l in p.splitlines())]
for i, stmt in enumerate(parts):
    title = next((l.strip("- ").strip() for l in stmt.splitlines() if l.startswith("-- Q1a") or l.startswith("-- Q1b")), "")
    if i: print()
    if title: print(title.split(":")[0])
    show(db.execute(stmt))
