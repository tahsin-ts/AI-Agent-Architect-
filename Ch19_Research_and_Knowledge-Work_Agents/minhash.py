"""Q7 alternative. MinHash + LSH: find near-duplicate candidates
without comparing every pair of documents."""
import zlib
import numpy as np
from origins import shingles, jaccard

P = (1 << 31) - 1                            # a large prime

def signatures(texts, n_perm=60, seed=7, k=5):
    """One row per text: the min of n_perm hash functions."""
    rng = np.random.default_rng(seed)
    a = rng.integers(1, P, n_perm, dtype=np.int64)
    b = rng.integers(0, P, n_perm, dtype=np.int64)
    sigs = []
    for t in texts:
        x = np.array([zlib.crc32(s.encode()) & 0x7FFFFFFF
                      for s in shingles(t, k)], dtype=np.int64)
        sigs.append(((np.outer(a, x) + b[:, None]) % P).min(axis=1))
    return np.array(sigs)

def candidates(sigs, bands=20, rows=3):
    """Texts that match on every row of any one band collide."""
    buckets = {}
    for i, s in enumerate(sigs):
        for bnd in range(bands):
            key = (bnd, s[bnd * rows:(bnd + 1) * rows].tobytes())
            buckets.setdefault(key, []).append(i)
    pairs = set()
    for ids in buckets.values():
        pairs.update((ids[x], ids[y]) for x in range(len(ids))
                     for y in range(x + 1, len(ids)))
    return pairs

def p_candidate(j, bands=20, rows=3):
    """Chance a pair with Jaccard j becomes a candidate."""
    return 1 - (1 - j ** rows) ** bands

if __name__ == "__main__":
    from extract import load
    docs = load()
    texts = [d["text"] for d in docs]
    sigs = signatures(texts)
    cand = candidates(sigs)
    sh = [shingles(t) for t in texts]
    dup = sorted((docs[i]["id"], docs[j]["id"]) for i, j in cand
                 if jaccard(sh[i], sh[j]) >= 0.5)
    n = len(docs)
    print(f"pairs: all {n * (n - 1) // 2}, LSH candidates "
          f"{len(cand)}, near duplicates {len(dup)}")
    est = (sigs[8] == sigs[9]).mean()
    print(f"S09-S10 Jaccard exact {jaccard(sh[8], sh[9]):.2f}, "
          f"MinHash estimate {est:.2f}")
    for j in (0.3, 0.5, 0.7, 0.9):
        print(f"  P(candidate | Jaccard {j}) = {p_candidate(j):.3f}")
