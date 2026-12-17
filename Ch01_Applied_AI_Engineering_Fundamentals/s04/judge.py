# 5.7 Alternative: no gold file. A stronger model reads each
# invoice and the extraction, and says which fields are right.
import random
from models import extract
from score import score, FIELDS

MISS = 0.06         # says "right" when wrong [A]
FALSE_ALARM = 0.02  # says "wrong" when right [A]
SAME_BLIND = 0.60   # shares the multi-page total mistake [A]

def judge(model, doc):
    """MOCK judge: field -> right? The mock reads the gold to
    simulate reading the document, then errs at set rates."""
    p = extract(model, doc)
    truth = score(p, doc["gold"])
    r = random.Random(f"judge{model}{doc['id']}")
    out = {}
    for f in FIELDS:
        miss = MISS
        if f == "total" and doc["pages"] > 1:
            miss = SAME_BLIND     # it reads page 1 the same way
        if truth[f]:
            out[f] = r.random() >= FALSE_ALARM
        else:
            out[f] = r.random() < miss
    return out

def estimate(model, docs):
    """Share of invoices the judge calls all-right, by type."""
    by = {}
    for d in docs:
        by.setdefault(d["slice"], []).append(
            all(judge(model, d).values()))
    return {s: sum(v) / len(v) for s, v in by.items()}
