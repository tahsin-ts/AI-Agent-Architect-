# Train the same tiny router on four versions of the data and score it on three sets. Only the data changes.
import random
from data import logs, golden, production
from tinymodel import Router
from clean import dedup
from split import decontaminate, group_split
from audit import relabel
import prod_pipeline as pp

def random_split(rows, share=0.1, seed=1):
    rows = rows[:]; random.Random(seed).shuffle(rows); cut = int(len(rows) * (1 - share))
    return rows[:cut], rows[cut:]

L, P = logs(), production(); G = golden(L)
for i, r in enumerate(L): r["id"] = i
res = []
tr, te = random_split(L); res.append(("A  raw logs, random row split", Router().fit(tr), te))
rows = dedup(L); rows, _ = decontaminate(rows, G); tr, dev = group_split(rows)
res.append(("B  + dedup, decontaminate, customer split", Router().fit(tr), dev))
before = {r["id"]: r["tool"] for r in rows}
relabel(rows, lambda r: r["true"]); tr, dev = group_split(rows)
res.append(("C  + label audit and relabelling", Router().fit(tr), dev))
reviews = [(r["id"], r["tool"]) for r in rows if r["tool"] != before[r["id"]]]
tr, dev, _ = pp.build(L, {"golden": G}, reviews, {}, log=lambda m: None)
res.append(("D  production build (5.5), same reviews", Router().fit(tr), dev))
print(f"{'training data':<44}{'held-out*':>10}{'golden':>9}{'production':>12}")
for name, m, held in res:
    print(f"{name:<44}{m.accuracy(held):>10.1%}{m.accuracy(G):>9.1%}{m.accuracy(P):>12.1%}")
print("* held-out = test split (A) or dev split (B-D), scored against the labels in the training data")
m = res[0][1]
copied = [g for g in G if not g["customer"].startswith("G")]
print(f"golden, A model: {m.accuracy(copied):.1%} on the 40 copied rows, "
      f"{m.accuracy([g for g in G if g['customer'].startswith('G')]):.1%} on the other 260")
mc = res[2][1]; v = [p for p in P if p["vague"]]
print(f"production, C model: {mc.accuracy([p for p in P if not p['vague']]):.1%} on clear messages, "
      f"{mc.accuracy(v):.1%} on the {len(v)} vague ones")
new = [p for p in P if any(w in p["text"] for w in ("pkg", "trace", "no sign of", "shift", "postpone", "dented", "leaking"))]
print(f"production, C model: {mc.accuracy(new):.1%} on the {len(new)} messages using the new market's words")
