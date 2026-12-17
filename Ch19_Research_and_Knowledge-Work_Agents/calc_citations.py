"""Scenario 04 worked numbers for Brief. [S] seeded simulation on a
synthetic corpus, [A] assumed, [D] derived by the formula shown."""
import random
from anchors import anchor, resolve, cut, NEG

rng = random.Random(196)
WORDS = ("court clause party contract held found agreed term notice "
         "breach damages lease tenant owner payment duty claim").split()

def sentence():
    w = [rng.choice(WORDS) for _ in range(rng.randint(12, 40))]
    if rng.random() < 0.35:                     # a qualifier inside
        w.insert(rng.randint(3, len(w) - 1),
                 rng.choice(["not", "unless", "except"]))
    return " ".join(w).capitalize() + "."

docs = [" ".join(sentence() for _ in range(120)) for _ in range(40)]

def chunks(text, size):
    w, out, pos = text.split(" "), [], 0
    for i in range(0, len(w), size):
        part = " ".join(w[i:i + size])
        out.append((pos, pos + len(part)))
        pos += len(part) + 1
    return out

cites = []                         # (doc, start, end) of a sentence
for d, text in enumerate(docs):
    starts = [0] + [i + 2 for i in range(len(text))
                    if text.startswith(". ", i)]
    for s in rng.sample(starts[:-1], 10):
        e = text.find(".", s) + 1
        cites.append((d, s, e))

def holds(ch, s, e):
    return [i for i, (a, b) in enumerate(ch) if a <= s < b][0]

old = [chunks(t, 120) for t in docs]          # chunker v1 [A]
new = [chunks(t, 90) for t in docs]           # chunker v2 [A]
def still_inside(d, s, e):
    i = holds(old[d], s, e)               # the id stored at citing
    if i >= len(new[d]):
        return False
    a, b = new[d][i]                      # same id after re-index
    return a <= s and e <= b
same = sum(still_inside(d, s, e) for d, s, e in cites)
ok = sum(resolve(anchor(d, 1, docs[d], s, e), docs[d]) == (s, e)
         for d, s, e in cites)
n = len(cites)
print(f"{n} citations, re-chunked 120 -> 90 words [S]:")
print(f"  same chunk id still holds the sentence: {same}/{n} "
      f"({100 * same / n:.1f}%)")
print(f"  anchor resolves to the same span:       {ok}/{n} "
      f"({100 * ok / n:.1f}%)")
quotes = [docs[d][s:e] for d, s, e in cites]
long_q = [q for q in quotes if len(q.split()) > 25]
lost = sum(bool(NEG.search(q)) and not NEG.search(cut(q)[0])
           for q in long_q)
safe = sum(bool(NEG.search(q)) and not NEG.search(cut(q)[1])
           and not cut(q)[1].endswith("…") for q in long_q)
print(f"quotes over 25 words: {len(long_q)}; blind cut drops a "
      f"qualifier in {lost} ({100 * lost / len(long_q):.1f}%); "
      f"safe cut: {safe}")
A_DAY, C = 6_000, 12                      # [A] answers, citations
ENT_S, PAR = 0.6, 12                      # [A] s per check, parallel
REC = 120                                 # [A] bytes per anchor
print(f"verifier time per answer [D]: {C} checks / {PAR} parallel x "
      f"{ENT_S} s = {C / PAR * ENT_S:.1f} s")
for x in (1, 10, 100):
    per_day = A_DAY * x * C
    print(f"  {x:3}x: {per_day:9,} citations a day, "
          f"{per_day * REC / 1e6:6.1f} MB of anchors a day, "
          f"{per_day * ENT_S / 86400 * 3:6.1f} checks in flight at "
          f"peak 3x [D]")
print("sensitivity: bad citations shown [D] = failure rate x "
      "(1 - verifier catch rate)")
for f in (0.29, 0.10, 0.03):
    row = [f * (1 - c) for c in (0.90, 0.95, 0.99)]
    print(f"  failures before verifier {f:.0%}: catch 90%, 95%, 99%: "
          + "  ".join(f"{100 * v:5.2f}%" for v in row))
