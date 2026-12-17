"""Step 8: time exact all-pairs Jaccard against MinHash + LSH as
the corpus grows. Synthetic stories with 0-3 syndicated copies."""
import itertools, random, time
from origins import shingles, jaccard
from minhash import signatures, candidates

random.seed(8)
VOCAB = [f"w{i}" for i in range(3000)]

def corpus(n):
    out = []
    while len(out) < n:
        story = " ".join(random.choices(VOCAB, k=80))
        out.append(story)
        for _ in range(random.randint(0, 3)):
            tail = " ".join(random.choices(VOCAB, k=8))
            out.append("from the wires " + story + " " + tail)
    return out[:n]

if __name__ == "__main__":
    print(f"{'docs':>6} {'pairs':>10} {'exact s':>8} "
          f"{'lsh cand':>9} {'lsh s':>7} {'same dups':>9}")
    for n in (250, 1000, 2000):
        texts = corpus(n)
        sh = [shingles(t) for t in texts]
        t0 = time.perf_counter()
        exact = {(i, j) for i, j in
                 itertools.combinations(range(n), 2)
                 if jaccard(sh[i], sh[j]) >= 0.5}
        t1 = time.perf_counter()
        cand = candidates(signatures(texts))
        lsh = {(i, j) for i, j in cand
               if jaccard(sh[i], sh[j]) >= 0.5}
        t2 = time.perf_counter()
        print(f"{n:6d} {n * (n - 1) // 2:10,d} {t1 - t0:8.2f} "
              f"{len(cand):9,d} {t2 - t1:7.2f} {str(exact == lsh):>9}")
