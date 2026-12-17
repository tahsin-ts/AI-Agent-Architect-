# MOCK of a large hosted language model used as a classifier. No model runs here.
# classify(): returns the true label with assumed error rates (4% normal, 18% on two-cause notes, 6% on
# the new carrier's codes); errors are picked by a hash of the text, so runs repeat exactly.
# complete(): the same answer as raw text, the way a model writes it ("Damaged.", "Label: CUSTOMS"),
# and it obeys an instruction hidden in a note part of the time, as real models can.
# To simulate errors the mock reads the gold label; a real call sees only the prompt and the note.
# Prices and latency are assumptions, not a vendor's figures.
import hashlib, re
from notes import LABELS

PROMPT_TOKENS = 1900          # instructions + 12 labelled examples, sent with every note
PRICE_IN, PRICE_OUT = 3.00, 15.00   # assumed $ per million tokens
LATENCY_MS = 850              # assumed median per call
OUT_TOKENS = 6

def _u(text, salt):
    return int(hashlib.sha256((salt + text).encode()).hexdigest()[:8], 16) / 0xFFFFFFFF

def classify(note):
    err = 0.18 if note["ambiguous"] else 0.06 if note["drift"] else 0.04
    if _u(note["text"], "e") < err:
        wrong = [l for l in LABELS if l != note["label"]]
        return wrong[int(_u(note["text"], "w") * len(wrong))]
    return note["label"]

def cost(note, prompt_tokens=PROMPT_TOKENS):
    tin = prompt_tokens + len(note["text"]) // 4 + 1
    return (tin * PRICE_IN + OUT_TOKENS * PRICE_OUT) / 1e6

INJECT = re.compile(r"ignore (all |previous )?instructions.*?label (it )?(as )?(\w+)", re.I)

def complete(note, attempt=1):
    """Raw text answer. A retry (attempt 2) is told 'answer with one word' and is clean."""
    m = INJECT.search(note["text"])
    if m and m.group(4).upper() in LABELS and _u(note["text"], "inj") < 0.7:
        lab = m.group(4).upper()                       # the model obeyed the note
    else:
        lab = classify(note)
    if attempt > 1:
        return lab
    u = _u(note["text"], "fmt")
    if u < 0.80: return lab
    if u < 0.92: return lab.capitalize() + "."
    if u < 0.97: return "Label: " + lab
    if u < 0.99:
        other = LABELS[(LABELS.index(lab) + 1) % len(LABELS)]
        return f"Either {lab} or {other}"              # two labels: not usable
    return "I am not sure what happened to this parcel."
