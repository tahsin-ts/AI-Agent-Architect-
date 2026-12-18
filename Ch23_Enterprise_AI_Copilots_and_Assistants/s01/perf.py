# Step 8 input: time each stage of one production answer over 400
# pilot questions. The model call is mocked, so its latency is an
# assumption.
import time
from data import load_db
from retrieve import Index, allowed_docs
from copilot import fingerprint, norm, pilot_log
from prod import rewrite
from answer import grounded

MODEL_MS, MODEL_P95_MS = 900, 2600    # [A] hosted model, p50 / p95


def timed(fn, items):
    t0 = time.perf_counter()
    out = [fn(x) for x in items]
    return (time.perf_counter() - t0) * 1000 / len(items), out


if __name__ == "__main__":
    db = load_db()
    ix = Index(db)
    qs = pilot_log(db)[:400]
    ms_acl, oks = timed(lambda q: allowed_docs(db, q["user"],
                                               q["as_of"]), qs)
    ms_fp, _ = timed(fingerprint, oks)
    ms_rw, rq = timed(lambda q: rewrite(norm(q["q"])), qs)
    pairs = list(zip(rq, oks))
    ms_s, hits = timed(lambda p: ix.search(p[0], 5, allowed=p[1]),
                       pairs)
    trip = list(zip(rq, hits))
    ms_g, _ = timed(lambda t: grounded(t[0], t[1], ix.text), trip)
    total = 0
    for name, ms in (("allowed docs (SQL)", ms_acl),
                     ("fingerprint", ms_fp), ("glossary rewrite", ms_rw),
                     ("search, pre-filtered", ms_s),
                     ("grounded answer (mock)", ms_g)):
        total += ms
        print(f"{name:<24} {ms:8.3f} ms/question  [M]")
    print(f"{'code path total':<24} {total:8.3f} ms/question  [M]")
    print(f"{'model call p50/p95':<24} {MODEL_MS} / {MODEL_P95_MS} ms"
          "  [A]")
