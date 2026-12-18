# Q3: grounded answers. Every sentence must cite a paragraph the
# user may read, and the paragraph must contain what the sentence
# says. Anything else is dropped; if nothing is left, the copilot
# refuses with words that reveal nothing about other documents.
from mock_model import generate
from retrieve import tokens

REFUSAL = ("I could not find this in the documents you can open. "
           "Your team leader or the library search may help.")


def supported(claim, para, min_share=0.6):
    """Share of the claim's words (and every number) in the para."""
    c, p = tokens(claim), set(tokens(para))
    if not c:
        return False
    nums = [w for w in c if any(ch.isdigit() for ch in w)]
    if any(n not in p for n in nums):
        return False                 # a number must match exactly
    return sum(w in p for w in c) / len(c) >= min_share


def grounded(question, hits, text):
    """hits: para ids the user may read; text: id -> paragraph."""
    raw = generate(question, [(h, text[h]) for h in hits])
    kept, dropped = [], []
    for sent, cite in raw:
        if cite in hits and supported(sent, text[cite]):
            kept.append((sent, cite))
        else:
            dropped.append((sent, cite))
    if not kept:
        return dict(refused=True, text=REFUSAL, cites=[],
                    dropped=dropped)
    return dict(refused=False, cites=[c for _, c in kept],
                text=" ".join(f"{s} [{c}]" for s, c in kept),
                dropped=dropped)


def vendor(question, seen, citable, text):
    """The vendor plan: the model sees everything ranked; only the
    citation marks are filtered, the sentences stay."""
    raw = generate(question, [(h, text[h]) for h in seen])
    if not raw:
        return dict(refused=True, text=REFUSAL, cites=[], used=[])
    parts = [f"{s} [{c}]" if c in citable else s for s, c in raw]
    return dict(refused=False, text=" ".join(parts),
                cites=[c for _, c in raw if c in citable],
                used=[c for _, c in raw])


if __name__ == "__main__":
    from data import load_db
    from retrieve import Index, pre_filter, post_filter
    db = load_db()
    ix = Index(db)
    for user, q in [("home_handler", "What is the escape of water "
                     "excess on Home Plus?"),
                    ("home_handler", "When should an escape of "
                     "water claim be referred to SIU?")]:
        print(f"{user}: {q}")
        seen, cite = post_filter(ix, db, user, q)
        print("  vendor  :", vendor(q, seen, cite, ix.text)["text"])
        hits, _ = pre_filter(ix, db, user, q, "2026-09-14")
        print("  grounded:", grounded(q, hits, ix.text)["text"])
