# Runs a .sql file against shop.db and prints the result as a table.
import sqlite3, sys, os
here = os.path.dirname(os.path.abspath(__file__))
db = sqlite3.connect(os.path.join(here, "shop.db"))
cur = db.execute(open(sys.argv[1]).read())
cols = [d[0] for d in cur.description]; rows = cur.fetchall()
w = [max(len(str(x)) for x in [c] + [r[i] for r in rows]) for i, c in enumerate(cols)]
print("  ".join(c.ljust(n) for c, n in zip(cols, w)))
for r in rows: print("  ".join(str(x).ljust(n) for x, n in zip(r, w)))
