# Stands in for the language model. It reads numbered evidence and
# writes one answer sentence from the paragraph that best matches
# the question, with its citation. A seeded hash adds two mistakes
# real models make: citing the wrong paragraph (3%) and adding a
# sentence no paragraph supports (4%). No model is called.
import hashlib
from retrieve import tokens

EXTRA = "The customer may also be due a goodwill payment."


def h100(*parts):
    return int(hashlib.sha256("|".join(parts).encode())
               .hexdigest(), 16) % 100


def claim_of(text):
    """'Escape of water. The excess is £350.' -> the claim part."""
    head, _, rest = text.partition(". ")
    return rest if rest and len(head.split()) <= 4 else text


def generate(question, evidence):
    """evidence: [(para_id, text)] in rank order -> [(text, cite)]"""
    q = set(tokens(question))
    if not evidence or not q:
        return []
    share = [len(q & set(tokens(t))) / len(q) for _, t in evidence]
    i = max(range(len(evidence)), key=lambda j: (share[j], -j))
    if share[i] < 0.4:               # nothing relevant: say so
        return []
    pid, text = evidence[i]
    h = h100(question, pid)
    cite = pid
    if h < 3 and len(evidence) > 1:  # slip: the neighbour's id
        cite = evidence[(i + 1) % len(evidence)][0]
    out = [(claim_of(text), cite)]
    if 3 <= h < 7:                   # a sentence of its own
        out.append((EXTRA, pid))
    return out
