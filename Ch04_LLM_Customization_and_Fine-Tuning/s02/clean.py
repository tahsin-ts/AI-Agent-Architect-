# Q1: scrub personal data, then drop exact and near-duplicate rows.
# Re-sends differ only in the tracking number, so they are compared
# on a "skeleton" with numbers masked; near copies by word 3-grams.
import re
from collections import defaultdict

EMAIL = re.compile(r"\S+@\S+\.\w+")
PHONE = re.compile(r"\b07\d{9}\b")

def scrub(t):
    return PHONE.sub("<phone>", EMAIL.sub("<email>", t))

def skeleton(t):
    t = re.sub(r"kf\d+", "kf#", scrub(t).lower())
    return " ".join(t.split())

def shingles(t, n=3):
    w = skeleton(t).split()
    return {" ".join(w[i:i + n])
            for i in range(max(1, len(w) - n + 1))}

def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 1.0

def dedup(rows, near=0.8):
    """Keeps the first of each group of copies; returns new dicts
    with '_sh' (the shingle set) for the later steps."""
    seen, first = set(), []
    for r in rows:
        k = skeleton(r["text"])
        if k not in seen:
            seen.add(k)
            first.append(r)
    index, out = defaultdict(list), []
    for r in first:
        sh = shingles(r["text"])
        cands = {j for s in sh for j in index[s]}
        if any(jaccard(sh, out[j]["_sh"]) >= near
               for j in cands):
            continue
        out.append(dict(r, text=scrub(r["text"]), _sh=sh))
        for s in sh:
            index[s].append(len(out) - 1)
    return out
