# Step 8 support: real time of our own code per draft on the build machine [M] (the model is mocked).
import sqlite3, time, random, statistics, os
import jobs, guard
from verify import verify, sentences
from claims import extract
from periods import parse_period
from nightlib import night

db = sqlite3.connect("out/desk_C.db")
bodies = [b for (b,) in db.execute("SELECT body FROM published")]
t = []
for b in bodies:
    s = time.perf_counter()
    for sen in sentences(b):
        extract(sen); parse_period(sen)
    guard.check(b)
    t.append(time.perf_counter() - s)
print(f"claims + periods + guard over {len(bodies)} drafts: median {statistics.median(t) * 1e3:.2f} ms, "
      f"p99 {sorted(t)[int(len(t) * .99)] * 1e3:.2f} ms per draft [M]")

if os.path.exists("out/perf.db"): os.remove("out/perf.db")
q = jobs.open_db("out/perf.db")
for i in range(2000): jobs.enqueue(q, f"F{i}", 1)
s = time.perf_counter(); n = 0
while (j := jobs.claim(q, "w1", 0.0)):
    for k in range(1, 8): jobs.save_sentence(q, j, "w1", k, "text")
    jobs.publish(q, j, "w1", "body", 1.0); n += 1
el = time.perf_counter() - s
print(f"job queue, {n} drafts (claim + 7 checkpoints + publish): {el / n * 1e3:.2f} ms per draft, "
      f"{n / el:,.0f} drafts/s on one SQLite file [M]")

s = time.perf_counter(); r = night(label="perf")
print(f"whole simulated night (600 filings, mock model): {time.perf_counter() - s:.1f} s of real time [M]; "
      f"simulated finish {r['finish_minutes']} min")
