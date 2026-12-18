# Step 8 input: time each router stage on one real week (2,100
# emails). The model call is mocked, so its latency is an assumption.
import time
from data import load_db, erp_lookup
from mock_model import classify
from poc import SAFETY, ORDER, strip_quoted

MODEL_MS = 650      # [A] p50 latency of a hosted model call
MODEL_P95_MS = 1900  # [A] p95


def timed(fn, items):
    t0 = time.perf_counter()
    for x in items:
        fn(x)
    return (time.perf_counter() - t0) * 1000 / len(items)


if __name__ == "__main__":
    db = load_db()
    week = [b for (b,) in db.execute(
        "SELECT body FROM emails WHERE week = 12")]
    clean = [strip_quoted(b) for b in week]
    stages = [("strip quoted text", lambda b: strip_quoted(b), week),
              ("safety screen", lambda b: SAFETY.search(b), clean),
              ("order number", lambda b: ORDER.findall(b), clean),
              ("classify (mock)", classify, clean),
              ("ERP lookup (mock)",
               lambda b: erp_lookup("TW-100000"), clean)]
    total = 0.0
    for name, fn, xs in stages:
        ms = timed(fn, xs)
        total += ms
        print(f"{name:<20} {ms:8.4f} ms/email  [M]")
    print(f"{'code path total':<20} {total:8.4f} ms/email  [M]")
    print(f"{'model call p50/p95':<20} {MODEL_MS} / {MODEL_P95_MS} ms"
          "  [A]")
