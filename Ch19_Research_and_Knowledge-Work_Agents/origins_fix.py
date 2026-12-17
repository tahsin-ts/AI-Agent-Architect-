"""Q6 fix. Strip each publisher's repeated boilerplate, then join
near copies by containment (shared shingles over the smaller set),
so a short copy inside a long page still counts as a copy."""
from collections import Counter
from origins import UnionFind, shingles, PRIMARY

def strip_boilerplate(docs, k=5, share=0.5):
    """Drop shingles that appear on most pages of one publisher."""
    sh = {d["id"]: shingles(d["text"], k) for d in docs}
    by_pub = {}
    for d in docs:
        by_pub.setdefault(d["publisher"], []).append(d["id"])
    for pub, ids in by_pub.items():
        if len(ids) < 3:                 # too few pages to tell
            continue
        seen = Counter(s for i in ids for s in sh[i])
        common = {s for s, n in seen.items() if n / len(ids) > share}
        for i in ids:
            sh[i] -= common
    return sh

def containment(a, b):
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0

def origins(docs, sim=0.8, k=5):
    ids = {d["id"] for d in docs}
    uf = UnionFind(ids)
    first_by_pub = {}
    for d in docs:
        if d["type"] in PRIMARY:
            p = d["publisher"]
            uf.union(d["id"], first_by_pub.setdefault(p, d["id"]))
        for c in d.get("cites", []):
            if c in ids:
                uf.union(d["id"], c)
    sh = strip_boilerplate(docs, k)
    for i, a in enumerate(docs):
        for b in docs[i + 1:]:
            if containment(sh[a["id"]], sh[b["id"]]) >= sim:
                uf.union(a["id"], b["id"])
    return {d["id"]: uf.find(d["id"]) for d in docs}
