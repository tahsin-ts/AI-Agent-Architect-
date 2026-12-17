# Runs every statement in a .sql file against a database and prints each result as a table.
# Usage: python3 run_queries.py queries.sql out/audit_day.db
import sqlite3, sys
db = sqlite3.connect(sys.argv[2])
for stmt in open(sys.argv[1]).read().split(";"):
    lines = [l for l in stmt.strip().splitlines()]
    if not any(l.strip() and not l.strip().startswith("--") for l in lines): continue
    print("\n".join(l for l in lines if l.startswith("--")))
    cur = db.execute(stmt)
    cols = [d[0] for d in cur.description]; rows = cur.fetchall()
    w = [max(len(str(x)) for x in [c] + [r[i] for r in rows]) for i, c in enumerate(cols)]
    print("  ".join(c.ljust(n) for c, n in zip(cols, w)))
    for r in rows: print("  ".join(str(x).ljust(n) for x, n in zip(r, w)))
    print()
