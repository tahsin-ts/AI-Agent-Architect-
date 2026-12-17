"""Step 8: measured time of each stage for one brief [M]."""
import time
from extract import load, extract_claims
from origins import origins
from verdict import verdict
from brief import research, QUERIES

docs = load()
def t(fn, n=200):
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - t0) / n * 1000
claims = [c for d in docs for c in extract_claims(d)]
o = origins(docs)
ty = {d["id"]: d["type"] for d in docs}
rows = [("extract claims (mock)", t(lambda: [extract_claims(d)
                                             for d in docs])),
        ("origins, 21 docs, 210 pairs", t(lambda: origins(docs))),
        ("5 verdicts", t(lambda: [verdict([c for c in claims
          if c["attr"] == a], o, ty) for a in dict.fromkeys(
          c["attr"] for c in claims)])),
        ("whole brief (mock search)", t(lambda: research(docs,
                                                         QUERIES)))]
for name, ms in rows:
    print(f"  {name:30s} {ms:7.2f} ms")
