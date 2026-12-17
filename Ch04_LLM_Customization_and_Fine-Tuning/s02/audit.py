# Q3: find and fix wrong labels. People relabel a stratified sample
# per tool; tools under the bar are relabelled in full. A
# cross-validated model flags rows it is sure are mislabelled.
import random
import numpy as np
from data import TOOLS
from tinymodel import Router

def sample_agreement(rows, review, n=30, seed=3):
    rng, agree = random.Random(seed), {}
    for t in TOOLS:
        pool = [r for r in rows if r["tool"] == t]
        s = rng.sample(pool, min(n, len(pool)))
        agree[t] = sum(review(r) == t for r in s) / len(s)
    return agree

def cv_flags(rows, folds=5, conf=0.8):
    """Rows whose out-of-fold prediction is confident and
    disagrees with the stored label."""
    k = np.arange(len(rows)) % folds
    flagged = []
    for f in range(folds):
        tr = [r for r, i in zip(rows, k) if i != f]
        te = [r for r, i in zip(rows, k) if i == f]
        for r, p in zip(te, Router().fit(tr).proba(te)):
            if p.max() >= conf and TOOLS[p.argmax()] != r["tool"]:
                flagged.append(r)
    return flagged

def relabel(rows, review, bar=0.9):
    agree = sample_agreement(rows, review)
    weak = [t for t, a in agree.items() if a < bar]
    flagged = cv_flags(rows)
    queue = {id(r): r for r in rows if r["tool"] in weak}
    queue.update({id(r): r for r in flagged})
    changed = 0
    for r in queue.values():
        new = review(r)
        if new != r["tool"]:
            r["tool"], r["label_src"] = new, "review"
            changed += 1
    return {"agree": agree, "weak": weak, "flagged": len(flagged),
            "reviewed": len(queue), "changed": changed}
