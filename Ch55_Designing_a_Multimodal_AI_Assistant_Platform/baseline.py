# The first assistant, kept to measure against: plain PDF text
# layer, 300-character windows, keyword search, no unit filter,
# no check. Photos and voice notes are ignored.
import re
from corpus import PAGES, text_layer
from rag import tokens, read
from collections import Counter
import math

def windows(pages=PAGES, size=300, overlap=50):
    out = []
    for p in pages:
        t = text_layer(p)
        for s in range(0, max(len(t) - overlap, 1), size - overlap):
            if t[s:s + size].strip():
                out.append({"id": f"{p['model']}-p{p['page']}-w{s}",
                            "text": t[s:s + size], "page": p["page"]})
    return out

class _Hit:                          # same shape the reader expects
    def __init__(self, w):
        self.id, self.text, self.page = w["id"], w["text"], w["page"]
        self.modality, self.model = "text", None

def ask(q, chunks=None, k=3):
    chunks = chunks or windows()
    tf = [Counter(tokens(c["text"])) for c in chunks]
    avg = sum(sum(t.values()) for t in tf) / len(chunks)
    df = Counter(w for t in tf for w in t)
    def bm25(i, k1=1.5, b=0.75):
        n, s = sum(tf[i].values()), 0.0
        for w in tokens(q["text"]):
            f = tf[i].get(w, 0)
            if f:
                idf = math.log(1 + (len(chunks) - df[w] + .5)
                               / (df[w] + .5))
                s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * n / avg))
        return s
    scored = [(bm25(i), i) for i in range(len(chunks))]
    scored = [x for x in scored if x[0] > 0]
    scored.sort(key=lambda x: -x[0])
    hits = [_Hit(chunks[i]) for _, i in scored[:k]]
    out = read(q, hits)
    return {"answer": out["value"] or "not found", "cite": out["cite"],
            "hits": hits}
