"""Scenario 04, Step 4.5: the day after scanned cases were run
through a new OCR engine, the verifier rejected 18% of citations.
Seeded simulation [S] of 1,000 stored citations."""
import random
from anchors import anchor, resolve

rng = random.Random(64)
BASE = ("The court did not find the clause enforceable because the "
        "tenant had no notice of the term and the owner waived it.")

def reocr(text):
    """What the new engine changes: spacing, hyphen breaks, quotes;
    and, rarely, a real word that the old engine misread."""
    kind = "same"
    r = rng.random()
    if r < 0.10:
        text, kind = text.replace(" the ", "  the ", 1), "spacing"
    elif r < 0.16:
        text, kind = text.replace("enforceable", "enforce-\nable"), \
            "hyphen"
    elif r < 0.18:
        text, kind = text.replace("tenant's", "tenant’s"), "quote"
    elif r < 0.185:
        text, kind = text.replace("did not", "did now"), "word"
    return text, kind

def reocr_changed(text):
    new, kind = reocr(text)
    return new, (kind if new != text else "same")

cites = []
for i in range(1000):
    t = BASE.replace("tenant", "tenant's", 1) if i % 3 == 0 else BASE
    cites.append((t, anchor(f"case{i}", 1, t, 0, len(t),
                            normalise=False),
                  anchor(f"case{i}", 1, t, 0, len(t))))
print("-- verifier log, Dec 3 (anchors hashed on raw text) --")
kinds, raw_bad, norm_bad = {}, {}, {}
for t, a_raw, a_norm in cites:
    new, kind = reocr_changed(t)
    kinds[kind] = kinds.get(kind, 0) + 1
    if resolve(a_raw, new, normalise=False) is None:
        raw_bad[kind] = raw_bad.get(kind, 0) + 1
    if resolve(a_norm, new) is None:
        norm_bad[kind] = norm_bad.get(kind, 0) + 1
tot = sum(raw_bad.values())
print(f"verify citations=1000 hash_fail={tot} rate={tot / 10:.1f}% "
      f"entailment_fail=0")
print(f"{'OCR change':10s} {'citations':>9s} {'raw hash fails':>15s} "
      f"{'normalised fails':>17s}")
for k in ("same", "spacing", "hyphen", "quote", "word"):
    print(f"{k:10s} {kinds.get(k, 0):9d} {raw_bad.get(k, 0):15d} "
          f"{norm_bad.get(k, 0):17d}")
print("the 'word' rows are real changes in meaning: they must fail")
