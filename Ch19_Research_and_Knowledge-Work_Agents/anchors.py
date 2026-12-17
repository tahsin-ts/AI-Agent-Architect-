"""Scenario 04 helpers: a stable anchor for a cited span, and the
two checks the verifier runs on it. Used by calc_citations.py and
debug_ocr.py (not a listing in the book)."""
import hashlib, re

def norm(text):
    """Join OCR hyphen breaks, fold whitespace and quotes."""
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    text = text.replace("’", "'").replace("“", '"')
    return re.sub(r"\s+", " ", text).strip()

def sha(text, normalise):
    t = norm(text) if normalise else text
    return hashlib.sha256(t.encode()).hexdigest()[:16]

def anchor(doc_id, version, text, start, end, normalise=True):
    span = text[start:end]
    return {"doc": doc_id, "v": version, "start": start, "end": end,
            "sha": sha(span, normalise), "quote": span}

def resolve(a, text, normalise=True):
    """Find the cited span again in (possibly new) text of the
    document; returns new offsets or None."""
    span = text[a["start"]:a["end"]]
    if sha(span, normalise) == a["sha"]:
        return a["start"], a["end"]
    target = norm(a["quote"]) if normalise else a["quote"]
    hay = norm(text) if normalise else text
    i = hay.find(target)
    return None if i < 0 else (i, i + len(target))

NEG = re.compile(r"\b(not|no|never|unless|except|without)\b", re.I)

def cut(quote, words=25):
    """Blind cut (today) and safe cut (fix): never end a quote just
    before a qualifier or inside a clause."""
    w = quote.split()
    blind = " ".join(w[:words])
    if len(w) <= words:
        return blind, quote
    head = " ".join(w[:words])
    m = max(head.rfind(". "), head.rfind("; "), head.rfind(", "))
    safe = head[:m + 1] + " …" if m > 40 else quote
    return blind, safe
