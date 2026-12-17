# Q2: keep the eval set out of training, and split train/dev by
# customer so one person's wording never sits on both sides.
import hashlib, hmac
from clean import shingles, jaccard

def decontaminate(rows, evals, near=0.9):
    """Drops training rows that are near copies of any eval item."""
    gold = [shingles(g["text"]) for g in evals]
    keep, hits = [], 0
    for r in rows:
        if any(jaccard(r["_sh"], g) >= near for g in gold):
            hits += 1
        else:
            keep.append(r)
    return keep, hits

def customer_key(cid, secret=b"kf-split-v1"):
    """A keyed hash of the real customer id. It never changes
    between exports, so the same person lands in the same bucket."""
    d = hmac.new(secret, cid.encode(), hashlib.sha256)
    return int(d.hexdigest()[:8], 16) % 100

def group_split(rows, dev_share=15, pinned=("API",)):
    """Customers in buckets below dev_share go to dev. Pinned
    sources (an API client's auto-messages) always train."""
    train, dev = [], []
    for r in rows:
        c = r["customer"]
        to_dev = (customer_key(c) < dev_share
                  and not c.startswith(pinned))
        (dev if to_dev else train).append(r)
    return train, dev

def overlap(train, dev):
    return {r["customer"] for r in train} & \
        {r["customer"] for r in dev}
