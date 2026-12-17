"""Q2. Group documents into independent origins. Two documents share
an origin if the subject itself published both, if one cites the
other, or if their texts are near copies (Jaccard of word shingles)."""
import re

PRIMARY = {"primary"}            # the company's own filings and posts

def shingles(text, k=5):
    """The set of k-word sequences; $ . , stay inside words."""
    w = re.findall(r"[a-z0-9$.,]+", text.lower())
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}

def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0

class UnionFind:
    def __init__(self, items):
        self.p = {x: x for x in items}

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]       # path halving
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:                          # smaller id becomes root
            self.p[max(ra, rb)] = min(ra, rb)

def origins(docs, sim=0.5, k=5):
    """Map doc id -> origin id (the smallest id in its group)."""
    ids = {d["id"] for d in docs}
    uf = UnionFind(ids)
    first_by_pub = {}
    for d in docs:
        if d["type"] in PRIMARY:              # one voice: the subject
            p = d["publisher"]
            uf.union(d["id"], first_by_pub.setdefault(p, d["id"]))
        for c in d.get("cites", []):
            if c in ids:                      # a credit we can follow
                uf.union(d["id"], c)
    sh = {d["id"]: shingles(d["text"], k) for d in docs}
    for i, a in enumerate(docs):
        for b in docs[i + 1:]:
            if jaccard(sh[a["id"]], sh[b["id"]]) >= sim:
                uf.union(a["id"], b["id"])
    return {d["id"]: uf.find(d["id"]) for d in docs}

def clusters(origin):
    out = {}
    for doc, o in sorted(origin.items()):
        out.setdefault(o, []).append(doc)
    return out

if __name__ == "__main__":
    from extract import load
    docs = load()
    groups = clusters(origins(docs))
    print(f"{len(docs)} documents -> {len(groups)} independent origins")
    for o, ds in groups.items():
        print(f"  {o}: {' '.join(ds)}")
