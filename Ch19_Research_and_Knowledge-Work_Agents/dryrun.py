"""Dry runs for Steps 5.2, 5.3, 5.4 and 5.7 on tiny inputs, with
every intermediate value printed."""
import numpy as np
from origins import shingles, jaccard, UnionFind
from verdict import value_groups, verdict, naive
from brief import cite
from minhash import signatures, candidates

print("== 5.2 origins: 5 tiny documents, k = 3 ==")
docs = [("A", "co", "primary", "plant adds 8 gwh of capacity", []),
        ("B", "wire", "news", "wire: plant adds 8 gwh of capacity",
         []),
        ("C", "blog", "blog", "i hear the plant adds 8 gwh", ["B"]),
        ("D", "paper", "news", "reporters saw a large new plant", []),
        ("E", "co", "primary", "results show record revenue", [])]
sh = {d[0]: shingles(d[3], k=3) for d in docs}
for d in docs:
    print(f"  {d[0]} shingles: {len(sh[d[0]])}")
uf = UnionFind([d[0] for d in docs])
uf.union("E", "A")
print("  same primary publisher: E joins A ->", uf.p)
uf.union("C", "B")
print("  citation C -> B:                  ->", uf.p)
for i, a in enumerate(docs):
    for b in docs[i + 1:]:
        j = jaccard(sh[a[0]], sh[b[0]])
        if j > 0:
            act = "union" if j >= 0.5 else "keep apart"
            print(f"  jaccard {a[0]}-{b[0]} = {j:.2f} -> {act}")
            if j >= 0.5:
                uf.union(a[0], b[0])
print("  origins:", {d[0]: uf.find(d[0]) for d in docs})

print("== 5.3 verdict: capacity, 8 vs 14 GWh ==")
cl = [{"doc": "S02", "value": 8, "as_of": "2024-06-03"},
      {"doc": "S03", "value": 8, "as_of": "2024-06-03"},
      {"doc": "S07", "value": 8, "as_of": "2024-09-18"},
      {"doc": "S01", "value": 14, "as_of": "2026-03-12"},
      {"doc": "S08", "value": 14, "as_of": "2026-04-02"}]
origin = {"S02": "S01", "S03": "S01", "S07": "S07",
          "S01": "S01", "S08": "S08"}
dtype = {"S02": "primary", "S03": "aggregator", "S07": "news",
         "S01": "primary", "S08": "news"}
for g in value_groups(cl):
    print(f"  group value {g['value']}: docs "
          f"{[c['doc'] for c in g['claims']]}")
print("  old rule:", naive(cl))
v, g, gs = verdict(cl, origin, dtype)
for x in gs:
    print(f"  {x['value']}: origins {x['origins']} primary "
          f"{x['primary']} newest {x['newest']} score {x['score']}")
gap = (gs[0]["newest"] - gs[1]["newest"]).days
print(f"  gap {gap} days >= 90 -> {v}, value {g['value']}")

print("== 5.4 cite: recall line, one document per origin ==")
by_id = {"S15": {"id": "S15", "type": "news", "date": "2026-05-06"},
         "S16": {"id": "S16", "type": "aggregator",
                 "date": "2026-05-06"},
         "S19": {"id": "S19", "type": "forum", "date": "2026-05-05"}}
o = {"S15": "S15", "S16": "S15", "S19": "S15"}
print("  docs S16, S19, S15 all in origin S15 ->",
      cite(["S16", "S19", "S15"], by_id, o))

print("== 5.7 MinHash: 2 texts, 6 hashes, 3 bands x 2 rows ==")
t = ["the plant adds 8 gwh of annual cell capacity for grid",
     "energy desk the plant adds 8 gwh of annual cell capacity"]
s = signatures(t, n_perm=6, seed=7, k=3)
for i, row in enumerate(s):
    print(f"  text {i} signature: {[int(x) % 1000 for x in row]}"
          "  (last 3 digits)")
same = (s[0] == s[1])
print(f"  rows equal: {same.tolist()} -> estimate "
      f"{same.mean():.2f}; exact "
      f"{jaccard(shingles(t[0], 3), shingles(t[1], 3)):.2f}")
print("  candidate pairs:", candidates(s, bands=3, rows=2))
s60 = signatures(t, n_perm=60, seed=7, k=3)
print(f"  with 60 hashes: estimate {(s60[0] == s60[1]).mean():.2f},"
      f" candidates {candidates(s60)}")
