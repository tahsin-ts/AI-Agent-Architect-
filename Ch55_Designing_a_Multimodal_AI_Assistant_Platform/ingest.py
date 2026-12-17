# Q1. Document ingestion: manuals in, searchable chunks out.
# Sources: PDF pages (text), scanned pages (mock OCR), figures
# (mock vision captions). Every chunk keeps its metadata.
import hashlib, math, re
from dataclasses import dataclass, field
from corpus import ocr, caption

DIM = 256                          # size of the mock embedding

@dataclass
class Chunk:
    id: str
    text: str
    doc: str
    model: str
    rev: str
    tenant: str
    page: int
    modality: str                  # text | table | figure
    source: str                    # pdf | ocr | caption
    vec: list = field(default_factory=list, repr=False)

def clean(t):
    return re.sub(r"\s+", " ", t).strip()

def load(doc):
    """One (page, elements, source) per page, whatever the source."""
    for p in doc["pages"]:
        if p["scanned"]:
            yield p, ocr(p), "ocr"
        else:
            yield p, p["elements"], "pdf"

def chunk_page(doc, page, els, src):
    crumb = f"{doc['model']} {doc['id']} rev {doc['rev']} > "
    meta = dict(doc=doc["id"], model=doc["model"], rev=doc["rev"],
                tenant=doc["tenant"], page=page["page"])
    for i, el in enumerate(els):
        cid = f"{doc['id']}.{doc['rev']}-p{page['page']}-e{i}"
        head = crumb + el["title"] + ": "
        if el["kind"] == "table":            # one chunk per row
            for r, row in enumerate(el["rows"]):
                cells = "; ".join(f"{h}: {v}" for h, v
                                  in zip(el["header"], row))
                yield Chunk(f"{cid}-r{r}", clean(head + cells),
                            modality="table", source=src, **meta)
        elif el["kind"] == "figure":         # caption at ingest
            yield Chunk(cid, clean(head + caption(el)),
                        modality="figure", source="caption", **meta)
        else:
            yield Chunk(cid, clean(head + el["body"]),
                        modality="text", source=src, **meta)

def embed(text):
    """MOCK embedding: hashed words and 3-grams, unit length."""
    v = [0.0] * DIM
    words = re.findall(r"[a-z0-9]+", text.lower())
    grams = words + [w[i:i + 3] for w in words
                     for i in range(len(w) - 2)]
    for g in grams:
        h = int(hashlib.md5(g.encode()).hexdigest()[:8], 16)
        v[h % DIM] += 1.0 if h & 1 else -1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]

class Store:
    """All chunks; one active revision per document."""
    def __init__(self):
        self.chunks, self.active = {}, {}

    def ingest(self, doc):
        if not doc.get("pages") or not doc.get("model"):
            raise ValueError(f"{doc.get('id')}: no pages or model")
        new = []
        for page, els, src in load(doc):
            new += chunk_page(doc, page, els, src)
        for c in new:
            c.vec = embed(c.text)
        old = self.active.get(doc["id"])
        for c in new:                        # build first ...
            self.chunks[c.id] = c
        self.active[doc["id"]] = doc["rev"]  # ... then switch
        if old and old != doc["rev"]:
            self.chunks = {k: c for k, c in self.chunks.items()
                           if not (c.doc == doc["id"]
                                   and c.rev == old)}
        return {"doc": doc["id"], "rev": doc["rev"],
                "chunks": len(new), "replaced": old}

    def live(self, tenant="*"):
        return [c for c in self.chunks.values()
                if self.active.get(c.doc) == c.rev
                and c.tenant in ("*", tenant)]
