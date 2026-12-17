"""Dry runs for Step 5.5: the Fetcher's retries and the job's
crash, resume and publish-once behaviour, with a fake clock."""
import random
from extract import load
from fakeweb import FakeWeb, Clock, robots
from fetch import Fetcher, FetchError
from store import Store
from prod_brief import run_job, Crash
from brief import QUERIES

corpus = load()
print("== A. one page: 503, timeout, then 200 ==")
u = "https://grid-insider.example/S15"
web = FakeWeb(corpus, faults={u: [503, "timeout"]})
clk = Clock()
f = Fetcher(web.get, robots, clock=clk, sleep=clk.sleep,
            rng=random.Random(7))
text, hits = f.fetch(u)
for row in f.log:
    print(f"  try {row[1]}: {row[2]}")
print(f"  fake clock {clk.t:.2f}s, text starts: {text[:40]!r}")

print("== B. injected instruction on the blog page ==")
text, hits = f.fetch("https://battery-thoughts.example/S14")
print(f"  flagged: {hits}")
print(f"  stored tail: {text[-40:]!r}")

print("== C. refused before any request ==")
for bad in ("http://halden-ir.example/S01",
            "https://paywall.example/x"):
    try:
        f.fetch(bad)
    except FetchError as e:
        print(f"  {bad}: {e}")

print("== D. crash after 8 fetches, resume, publish once ==")
st = Store()
clk = Clock()
web = FakeWeb(corpus, faults={"https://cells-trade.example/S21":
                              [500] * 8})
f = Fetcher(web.get, robots, clock=clk, sleep=clk.sleep,
            rng=random.Random(7))
try:
    run_job(st, f, corpus, "halden-01", "w1", QUERIES, now=0,
            crash_after=8)
except Crash as e:
    print(f"  {e}; saved docs: {len(st.fetched('halden-01'))}")
print(f"  w2 at t=60: {run_job(st, f, corpus, 'halden-01', 'w2',
      QUERIES, now=60)['status']}  (w1 lease runs to t=120)")
r = run_job(st, f, corpus, "halden-01", "w2", QUERIES, now=121)
print(f"  w2 at t=121: {r['status']} {r['key']}, docs {r['docs']},"
      f" new this run {r['new']}")
print(f"  skipped: {r['skipped']}")
again = run_job(st, f, corpus, "halden-01", "w3", QUERIES, now=500)
print(f"  w3 runs it again: {again['status']}")
n = st.db.execute("SELECT COUNT(*) FROM brief").fetchone()[0]
print(f"  briefs stored: {n}")
for v, line in r["lines"]:
    print(f"    {v:13s} {line}")
