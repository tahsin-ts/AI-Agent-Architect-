"""Step 7: replay both rules on 400 simulated topics [S] with known
truth: independent reports, syndicated copies, rumours and stale
figures. Origins are given (as the origin step would find them)."""
import random
from verdict import verdict, naive

rng = random.Random(19)

def topic(i):
    truth = rng.choice([8, 14, 412, 1200, 2300])
    new, old = "2026-03-01", "2025-06-01"        # 273 days apart
    claims, origin, dtype = [], {}, {}
    def report(o, value, date, kind, copies):
        for c in range(copies + 1):
            d = f"t{i}o{o}c{c}"
            claims.append({"doc": d, "value": value, "as_of": date})
            origin[d] = f"o{o}"
            dtype[d] = kind if c == 0 else "aggregator"
    n_true = rng.choice([1, 1, 2, 2, 3, 4])      # independent voices
    for o in range(n_true):
        kind = "primary" if o == 0 and rng.random() < .5 else "news"
        report(o, truth, new, kind, rng.randint(0, 3))
    r = rng.random()
    if r < .30:                                  # a copied rumour
        report(9, truth * 10, new, "forum", rng.randint(2, 6))
    elif r < .36:                     # a copy nobody credited: the
        for o in (9, 10):             # origin step misses the link
            report(o, truth * 10, new, "news", rng.randint(1, 4))
    elif r < .56:                                # an outdated figure
        for o in (7, 8)[:rng.randint(1, 2)]:
            report(o, round(truth * .6), old, "news",
                   rng.randint(0, 3))
    return truth, claims, origin, dtype

rows = {"old": [0, 0, 0], "new": [0, 0, 0]}   # right, wrong, flagged
for i in range(400):
    truth, cl, o, t = topic(i)
    nv, nval, _ = naive(cl)
    if nv == "VERIFIED":
        rows["old"][0 if nval == truth else 1] += 1
    else:
        rows["old"][2] += 1
    v, g, _ = verdict(cl, o, t)
    if v in ("VERIFIED", "SUPERSEDED"):
        rows["new"][0 if g["value"] == truth else 1] += 1
    else:
        rows["new"][2] += 1
print(f"{'rule':22s} {'stated right':>12s} {'stated wrong':>12s} "
      f"{'wrong %':>8s} {'sent to analyst':>15s}")
for k, (ok, bad, flag) in rows.items():
    name = {"old": "3+ documents (old)",
            "new": "origins + verdicts"}[k]
    print(f"{name:22s} {ok:12d} {bad:12d} "
          f"{100 * bad / (ok + bad):8.1f} {flag:15d}")
