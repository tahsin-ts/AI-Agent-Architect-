"""Runs each query of a .sql file and prints a small table."""
import re, sqlite3, sys

db = sqlite3.connect(sys.argv[1])
script = open(sys.argv[2]).read()
for stmt in [s for s in script.split(";") if "SELECT" in s]:
    title = re.search(r"-- \d+\..*", stmt).group(0)
    cur = db.execute(stmt)
    cols = [d[0] for d in cur.description]
    rows = [[str(v) for v in r] for r in cur.fetchall()]
    w = [min(32, max(map(len, c))) for c in zip(cols, *rows)]
    cut = lambda v, n: v if len(v) <= n else v[:n - 1] + "~"
    print(title)
    for r in [cols] + rows:
        print("  " + "  ".join(cut(v, n).ljust(n) for v, n in zip(r, w)))
    print()
