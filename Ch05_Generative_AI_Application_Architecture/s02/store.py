# Q4 driver: loads the gateway's log from the simulated hour (simulate.py) into SQLite with
# schema.sql, then runs every named query in queries.sql and prints its rows.
import sqlite3, re, sys
from simulate import run

def load(db=":memory:"):
    con = sqlite3.connect(db)
    con.executescript(open("schema.sql").read())
    _, _, _, gw = run("gateway")
    rows = [(r["t"], r["feature"], r["tenant"], r["outcome"], r["provider"], r["model"],
             r["tries"], r["tokens_in"], r["tokens_out"], r["cost_usd"], r["latency_s"])
            for r in gw.log]
    con.executemany("INSERT INTO gateway_calls (ts, feature, tenant, outcome, provider, model, "
                    "tries, tokens_in, tokens_out, cost_usd, latency_s) VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    return con, len(rows)

def queries():
    text = open("queries.sql").read()
    return re.findall(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", text, re.S)

if __name__ == "__main__":
    con, n = load()
    print(f"loaded {n:,} rows into gateway_calls")
    for name, sql in queries():
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        print(f"\n-- {name}")
        print("  ".join(f"{c:>14}" for c in cols))
        for row in cur.fetchall():
            print("  ".join(f"{str(v):>14}" for v in row))
