"""Step 8: ask time as the library grows, with and without the
unit filter running first. Timings are from this machine."""
import copy, time
from corpus import AH200, AH300
from ingest import Store
from questions import QUESTIONS
import rag

def library(n):
    s = Store()
    for i in range(n):
        d = copy.deepcopy(AH300 if i else AH200)
        if i:
            m = f"AH-{400 + i}"
            d["id"], d["model"] = f"{m}-SM", m
            for p in d["pages"]:
                p["model"] = m
        s.ingest(d)
    return s

q = QUESTIONS[0]
print(f"{'manuals':>8} {'chunks':>7} {'filter first ms':>16} "
      f"{'no filter ms':>13} {'answer':>8}")
for n in (10, 100, 1000):
    s = library(n)
    live = s.live()
    t0 = time.perf_counter()
    for _ in range(5):
        r = rag.answer(s, q)
    t1 = time.perf_counter()
    for _ in range(5):
        hits = rag.search(live, q["text"], None)
    t2 = time.perf_counter()
    print(f"{n:8,} {len(live):7,} {(t1 - t0) / 5 * 1000:16.2f} "
          f"{(t2 - t1) / 5 * 1000:13.1f} {r['answer']:>8}")
