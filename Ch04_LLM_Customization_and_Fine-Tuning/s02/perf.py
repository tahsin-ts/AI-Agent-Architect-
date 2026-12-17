# Step 8: time each pipeline stage on 1x, 4x and 8x the logs (more seeds of the same generator), one CPU core.
import time
from data import logs, golden
from clean import dedup, shingles, jaccard
from split import decontaminate, group_split
from audit import cv_flags

def pairwise(rows, near=0.8):
    out = []
    for r in rows:
        sh = shingles(r["text"])
        if not any(jaccard(sh, o) >= near for o in out): out.append(sh)
    return out

G = golden(logs())
print(f"{'rows':>7}{'dedup idx s':>13}{'kept':>7}{'pairwise s':>12}{'decon s':>9}{'split s':>9}{'cv 5 fits s':>13}")
for k in (1, 4, 8):
    L = [dict(r, customer=f"{s}{r['customer']}") for s in range(k) for r in logs(seed=7 + s)]
    t = time.perf_counter(); rows = dedup(L); a = time.perf_counter() - t
    if k <= 4:
        t = time.perf_counter(); pairwise(L); b = f"{time.perf_counter() - t:12.2f}"
    else:
        b = f"{'skipped':>12}"
    t = time.perf_counter(); rows, _ = decontaminate(rows, G); c = time.perf_counter() - t
    t = time.perf_counter(); group_split(rows); d = time.perf_counter() - t
    t = time.perf_counter(); cv_flags(rows); e = time.perf_counter() - t
    print(f"{len(L):>7}{a:>13.2f}{len(rows):>7}{b}{c:>9.2f}{d:>9.3f}{e:>13.2f}")
