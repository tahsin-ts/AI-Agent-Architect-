# Q4 driver: loads one seeded day of trip-planner streams into SQLite (schema stream_schema.sql)
# and runs the named queries in stream_queries.sql. Stream metadata is synthetic (2,000 streams,
# seeded); the events of three streams are the real 324 itinerary tokens.
import random, re, sqlite3
from model import TOKENS

NOW = 86_400.0

def load(db=":memory:"):
    con = sqlite3.connect(db)
    con.executescript(open("stream_schema.sql").read())
    rng = random.Random(9)
    for i in range(2000):
        start = rng.uniform(0, NOW - 120)
        ttft = rng.uniform(0.40, 0.70) + (rng.random() < 0.2) * rng.uniform(2, 9)   # 1 in 5 calls a tool first
        status = rng.choices(["done", "cancelled", "failed", "running"], [86, 10, 2, 2])[0]
        if status == "running":
            start = NOW - rng.uniform(5, 90)
        toks = 324 if status == "done" else rng.randint(1, 323)
        fin = None if status == "running" else start + ttft + toks * 0.018
        last = start + ttft + toks * 0.018
        con.execute("INSERT INTO streams VALUES (?,?,?,?,?,?,?,?,?)",
                    (f"s{i:04d}", f"u{rng.randint(1, 900)}", f"pod-{i % 3}", status, start, start + ttft,
                     last, fin, toks))
    for sid in ("s0001", "s0002", "s0003"):
        con.executemany("INSERT INTO stream_events VALUES (?,?,?,?)",
                        [(sid, k + 1, "token", t) for k, t in enumerate(TOKENS)])
    return con

def queries():
    text = open("stream_queries.sql").read()
    return dict(re.findall(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", text, re.S))

if __name__ == "__main__":
    con, q = load(), queries()
    rows = con.execute(q["resume"], {"sid": "s0002", "last": 60}).fetchall()
    print(f"-- resume s0002 after Last-Event-ID 60: {len(rows)} rows, first {rows[0]}, last {rows[-1]}")
    ab = con.execute(q["abandoned"], {"now": NOW}).fetchall()
    print(f"-- abandoned: {len(ab)} running streams idle > 30 s; top 3: {ab[:3]}")
    print("-- ttft_by_status")
    for r in con.execute(q["ttft_by_status"]):
        print("  ", r)
    before = con.execute("SELECT COUNT(*) FROM stream_events").fetchone()[0]
    con.execute(q["expire"], {"now": NOW + 7200})
    after = con.execute("SELECT COUNT(*) FROM stream_events").fetchone()[0]
    print(f"-- expire two hours later: stream_events {before} -> {after}")
