# Loads the simulated week into SQLite and runs the four saved queries.
import json, sqlite3

def load(path="out/week.json"):
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    db.executemany("INSERT INTO runs VALUES (:job, :portal, :shape, :design, :status, :outcome, "
                   ":reason, :seconds)", json.load(open(path)))
    return db

def run_queries(db):
    out = []
    for q in open("queries.sql").read().split("\n\n"):
        title = q.split("\n")[0].lstrip("- ")
        cur = db.execute(q)
        cols = [c[0] for c in cur.description]
        rows = [[str(v) for v in r] for r in cur.fetchall()]
        w = [max(len(x) for x in col) for col in zip(cols, *rows)]
        fmt = lambda r: "  ".join(x.ljust(w[0]) if i == 0 else x.rjust(w[i]) for i, x in enumerate(r))
        out.append(f"-- {title}\n" + fmt(cols))
        out += [fmt(r) for r in rows]
        out.append("")
    return "\n".join(out)

if __name__ == "__main__":
    print(run_queries(load()))
