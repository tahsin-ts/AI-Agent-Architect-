"""Step 8: context-building time and prompt tokens as chats grow.
Timings are from this machine; prices are assumptions."""
import random, time
from collections import defaultdict
from memory import ConversationMemory, words

class IndexedMemory(ConversationMemory):
    """Same context, but an inverted index finds candidate turns."""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.index = defaultdict(set)    # word -> turn numbers

    def add(self, role, text):
        if not super().add(role, text):
            return False
        for w in self.turns[-1]["words"]:
            self.index[w].add(len(self.turns) - 1)
        return True

    def relevant(self, query, older):
        ids = set()
        for w in words(query):
            ids |= self.index[w]
        hits = [self.turns[i] for i in ids if i < len(older)]
        return super().relevant(query, hits)

def chat(mem, n, seed=3):
    rng = random.Random(seed)            # 8 words from 5,000
    for _ in range(n):
        mem.add("user", " ".join(f"w{rng.randrange(5000)}"
                                 for _ in range(8)))
    return mem

Q = "w17 w4242 w999"
print(f"{'turns':>7} {'scan ms':>8} {'index ms':>9} {'same':>5} "
      f"{'history tokens':>15} {'sent tokens':>12}")
for n in (100, 1_000, 10_000, 100_000):
    a, b = chat(ConversationMemory(), n), chat(IndexedMemory(), n)
    t0 = time.perf_counter(); ca = a.context(Q)
    t1 = time.perf_counter(); cb = b.context(Q)
    t2 = time.perf_counter()
    full = sum(t["tok"] for t in a.turns)
    print(f"{n:7,} {1000 * (t1 - t0):8.2f} {1000 * (t2 - t1):9.2f} "
          f"{str(ca == cb):>5} {full:15,} {a.last['tokens']:12}")

USD_IN, N = 3.0, 1_000_000               # assumed $ per 1M tokens
full = sum(t["tok"] for t in chat(ConversationMemory(), 50).turns)
print(f"\nturn 50, per {N:,} requests (input tokens only): "
      f"whole history {full} tokens = ${full * USD_IN:,.0f}; "
      f"budget 160 = ${160 * USD_IN:,.0f}")
