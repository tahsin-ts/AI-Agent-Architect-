# Loads out/sim_rows.json into SQLite (schema.sql) and runs queries.sql, printing each result.
import json, sqlite3

def load(rows):
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    for r in rows:
        db.execute("INSERT INTO run VALUES (?,?,?,?,?,?,?,?,?)",
                   (r["run"], r["design"], r["task"], r["kind"], r["claim"], int(r["hidden"]),
                    r["calls"], r["secs"], r["prs"]))
        for b in r["blocks"]:
            db.execute("INSERT INTO block VALUES (?,?,?)", (r["run"], r["design"], b))
    return db

def run_queries(db):
    for q in open("queries.sql").read().split("\n\n"):
        title = q.splitlines()[0].lstrip("- ")
        cur = db.execute(q)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchall()
        w = [max(len(str(x)) for x in [c] + [r[i] for r in rows]) for i, c in enumerate(cols)]
        print(title)
        print("  " + "  ".join(c.ljust(w[i]) for i, c in enumerate(cols)))
        for r in rows:
            print("  " + "  ".join(str(x).ljust(w[i]) for i, x in enumerate(r)))
        print()

if __name__ == "__main__":
    run_queries(load(json.load(open("out/sim_rows.json"))))
