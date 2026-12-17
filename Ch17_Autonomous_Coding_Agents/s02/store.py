# Loads the symbol index of the sample repository into SQLite (schema.sql) and runs queries.sql.
import sqlite3
from repo_io import read_all
from symindex import Index


def load(ix):
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    for fq, (f, line, _) in ix.defs.items():
        db.execute("INSERT INTO symbol VALUES (?,?,?,?)", (fq, fq.rsplit(".", 1)[1], f, line))
    for fq, rs in ix.refs.items():
        db.executemany("INSERT INTO ref VALUES (?,?,?,?,?,?)", [(fq, *r) for r in rs])
    db.executemany("INSERT INTO lookup VALUES (?,?,?,?)", [(m, f, l, u) for f, l, m, u in ix.dynamic])
    return db


def run_queries(db):
    for q in open("queries.sql").read().split("\n\n"):
        cur = db.execute(q)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchall()
        w = [max(len(str(x)) for x in [c] + [r[i] for r in rows]) for i, c in enumerate(cols)]
        print(q.splitlines()[0].lstrip("- "))
        print("  " + "  ".join(c.ljust(w[i]) for i, c in enumerate(cols)))
        for r in rows:
            print("  " + "  ".join(str(x).ljust(w[i]) for i, x in enumerate(r)))
        print()


if __name__ == "__main__":
    db = load(Index(read_all("repo")))
    print(f"rows: symbol {db.execute('SELECT COUNT(*) FROM symbol').fetchone()[0]}, "
          f"ref {db.execute('SELECT COUNT(*) FROM ref').fetchone()[0]}, "
          f"lookup {db.execute('SELECT COUNT(*) FROM lookup').fetchone()[0]}\n")
    run_queries(db)
