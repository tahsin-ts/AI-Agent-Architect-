"""Run every statement in a .sql file against SQLite and print each
result as a psql-style table."""
import sqlite3, sys

def show(cur):
    cols = [c[0] for c in cur.description]
    rows = [["" if v is None else str(v) for v in r] for r in cur]
    w = [max(len(c), *(len(r[i]) for r in rows))
         for i, c in enumerate(cols)]
    isnum = [all(r[i].replace(".", "").replace("-", "").isdigit()
                 for r in rows) for i in range(len(cols))]
    print(" " + " | ".join(c.center(w[i]) for i, c in enumerate(cols)))
    print("-" + "-+-".join("-" * x for x in w) + "-")
    for r in rows:
        print(" " + " | ".join(v.rjust(w[i]) if isnum[i] else
                               v.ljust(w[i]) for i, v in enumerate(r)))

db = sqlite3.connect(sys.argv[1])
text = open(sys.argv[2]).read()
parts = [s for s in text.split(";\n") if s.strip()
         and not all(l.startswith("--") or not l.strip()
                     for l in s.splitlines())]
for i, stmt in enumerate(parts):
    if i:
        print()
    show(db.execute(stmt))
