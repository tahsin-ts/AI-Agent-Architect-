# Step 7: measured speeds [M] on this machine (one core). The LLM is a mock, so its time is not measured.
import time, sqlite3, os
from notes import TRAIN, TEST
from classic import NaiveBayes
from cascade import route
from prod_labeler import norm

def per(fn, rows, reps=5):
    best = 1e9
    for _ in range(reps):
        t0 = time.perf_counter()
        for r in rows: fn(r)
        best = min(best, (time.perf_counter() - t0) / len(rows))
    return best * 1000

t0 = time.perf_counter(); nb = NaiveBayes().fit(TRAIN); fit = time.perf_counter() - t0
sure = [n for n in TEST if route(n, nb)[1] == "nb"]
print(f"fit naive Bayes on {len(TRAIN):,} notes: {fit * 1000:.0f} ms [M]")
print(f"predict one note: {per(lambda n: nb.predict(n['text']), TEST):.3f} ms [M]")
print(f"cascade decision on a note it keeps: {per(lambda n: route(n, nb), sure):.3f} ms [M]")
print(f"cache key (norm): {per(lambda n: norm(n['text']), TEST):.4f} ms [M]")
db = sqlite3.connect(":memory:"); db.execute("CREATE TABLE t (id TEXT PRIMARY KEY, label TEXT)")
rows = [(f"N{i}", "DAMAGED") for i in range(20000)]
t0 = time.perf_counter()
for r in rows: db.execute("INSERT OR IGNORE INTO t VALUES (?,?)", r)
db.commit(); ins = (time.perf_counter() - t0) / len(rows) * 1000
print(f"SQLite insert-or-ignore, one commit per 20,000: {ins:.4f} ms a row [M]")
