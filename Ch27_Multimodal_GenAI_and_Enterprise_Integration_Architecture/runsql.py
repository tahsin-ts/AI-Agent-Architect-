# Run one .sql file against an SQLite database and print a psql-style table.
import sqlite3, sys

db, path = sys.argv[1], sys.argv[2]
cur = sqlite3.connect(db).execute(open(path).read())
cols = [c[0] for c in cur.description]
rows = [["" if v is None else str(v) for v in r] for r in cur.fetchall()]
w = [max(len(c), *(len(r[i]) for r in rows)) for i, c in enumerate(cols)]
num = [all(r[i].replace(".", "").replace("-", "").isdigit() for r in rows) for i in range(len(cols))]
print(" " + " | ".join(c.center(w[i]) for i, c in enumerate(cols)))
print("-" + "-+-".join("-" * x for x in w) + "-")
for r in rows:
    print(" " + " | ".join(v.rjust(w[i]) if num[i] else v.ljust(w[i]) for i, v in enumerate(r)))
