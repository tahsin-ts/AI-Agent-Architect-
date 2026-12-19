# Step 8: how long our own code takes per call, on this machine. [M]
import time
from api import create_run, get_run, resume
from data import TENANTS, open_db, raw, invoice
from engine import step
from tools import Tools
import random


def timed(fn, n):
    t0 = time.perf_counter()
    for i in range(n):
        fn(i)
    return (time.perf_counter() - t0) / n * 1000


if __name__ == "__main__":
    db, tools, rng = open_db(), Tools(), random.Random(8)
    N = 3000
    bodies = [raw(invoice(rng, TENANTS[i % 30], i)) for i in range(N)]
    ms = timed(lambda i: create_run(db, TENANTS[i % 30], f"k{i}",
                                    bodies[i], i), N)
    print(f"POST /runs (new run)         {ms:.3f} ms")
    ms = timed(lambda i: create_run(db, TENANTS[i % 30], f"k{i}",
                                    bodies[i], i), N)
    print(f"POST /runs (retry, same key) {ms:.3f} ms")
    ms = timed(lambda i: get_run(db, TENANTS[i % 30],
                                 f"run_{i + 1:06d}"), N)
    print(f"GET /runs/{{id}}               {ms:.3f} ms")
    ms = timed(lambda i: step(db, tools, f"run_{i + 1:06d}", i), N)
    print(f"one worker step (DB only)    {ms:.3f} ms")
    db.execute("UPDATE runs SET status = 'waiting'")
    v = {r[0]: r[1] for r in db.execute("SELECT id, version FROM "
                                         "runs")}
    ms = timed(lambda i: resume(db, TENANTS[i % 30],
               f"run_{i + 1:06d}", v[f"run_{i + 1:06d}"],
               "approve", "p", i), N)
    print(f"POST /runs/{{id}}/resume       {ms:.3f} ms")
    rows = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in ("runs", "steps", "messages", "idem_keys")}
    print("rows after the test:", rows)
