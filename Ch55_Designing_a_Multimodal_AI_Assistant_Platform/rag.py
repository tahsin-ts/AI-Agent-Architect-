# Q2. Grounded answers: which unit -> filter -> hybrid search
# -> mock reader -> grounding check -> cite or refuse.
# MOCKS: nameplate OCR, speech-to-text and read() (the LLM).
import math, re
from collections import Counter
from ingest import embed

NAMEPLATE = {"photo_0412.jpg": "AURORA MODEL AH-200 SER 2207-1183"}
SPEECH = {"voice_0907.wav": "what size capacitor does the fan "
          "motor on the a h three hundred take"}
SPOKEN = {"two hundred": "200", "three hundred": "300",
          "two fifty": "250"}
UNIT = re.compile(r"\bAH-\d{3}\b", re.I)
STOP = set("a an the of on for to in is what which does do how "
           "much many at this that my unit".split())

def unit_from(text, photo=None, voice=None):
    """The unit from typed or spoken words first, then the photo."""
    words = text + " " + SPEECH.get(voice, "")
    for spoken, digits in SPOKEN.items():
        words = re.sub(rf"\ba ?h {spoken}\b", f"AH-{digits}",
                       words, flags=re.I)
    said = {m.upper() for m in UNIT.findall(words)}
    seen = {m.upper() for m in UNIT.findall(NAMEPLATE.get(photo, ""))}
    if said and seen and said != seen:
        return None, f"words say {sorted(said)}, photo {sorted(seen)}"
    unit = sorted(said or seen)
    return (unit[0] if len(unit) == 1 else None), None

def tokens(t):
    return [w for w in re.findall(r"[a-z0-9]+(?:[-.][a-z0-9]+)*",
                                  t.lower()) if w not in STOP]

def search(chunks, query, unit, k=4, rrf=60):
    """Filter first, then BM25 and cosine, fused by rank (RRF)."""
    pool = [c for c in chunks if unit is None or c.model == unit]
    if not pool:
        return []
    tf = [Counter(tokens(c.text)) for c in pool]
    avg = sum(sum(t.values()) for t in tf) / len(pool)
    df = Counter(w for t in tf for w in t)
    q, qv = tokens(query), embed(query)
    def bm25(i, k1=1.5, b=0.75):
        n, s = sum(tf[i].values()), 0.0
        for w in q:
            f = tf[i].get(w, 0)
            if f:
                idf = math.log(1 + (len(pool) - df[w] + .5)
                               / (df[w] + .5))
                s += idf * f * (k1 + 1) / (
                    f + k1 * (1 - b + b * n / avg))
        return s
    kw = sorted(range(len(pool)), key=lambda i: -bm25(i))
    cos = lambda i: sum(a * b for a, b in zip(qv, pool[i].vec))
    vec = sorted(range(len(pool)), key=lambda i: -cos(i))
    score = Counter()
    for ranked in (kw, vec):
        for r, i in enumerate(ranked):
            score[i] += 1 / (rrf + r + 1)
    best = sorted(score, key=lambda i: -score[i])[:k]
    return [pool[i] for i in best]

def read(ask, hits):
    """MOCK reader (the LLM): JSON with a value and a cited id."""
    for c in hits:
        m = re.search(ask["pattern"], c.text, re.I)
        if m:
            return {"value": m.group(1), "cite": c.id, "how": "read"}
    for c in hits[:1]:            # under pressure, it guesses
        m = re.search(ask["shape"], c.text)
        if m:
            return {"value": m.group(0), "cite": c.id,
                    "how": "guessed"}
    return {"value": None, "cite": None, "how": "none"}

def verify(out, hits, unit):
    """The value must be read from a cited chunk about the unit."""
    cited = next((c for c in hits if c.id == out["cite"]), None)
    if out["value"] is None:
        return None, "no value found"
    if out["how"] != "read" or cited is None:
        return None, "value not stated next to the asked-for item"
    if out["value"] not in cited.text:
        return None, "value not in the cited chunk"
    if unit and cited.model != unit:
        return None, f"cited chunk is about {cited.model}"
    return cited, None

def answer(store, ask, tenant="*"):
    unit, clash = unit_from(ask.get("text", ""), ask.get("photo"),
                            ask.get("voice"))
    if clash:
        return {"status": "ask", "why": f"which unit? {clash}"}
    chunks = store.live(tenant)
    if unit and unit not in {c.model for c in chunks}:
        return {"status": "refused",
                "why": f"no manual for {unit} in the library"}
    query = ask.get("text", "") + " " + SPEECH.get(ask.get("voice"), "")
    hits = search(chunks, query, unit)
    out = read(ask, hits)
    cited, why = verify(out, hits, unit)
    if why:
        fig = hits[0] if hits else None     # top hit is a figure:
        if fig and fig.modality == "figure":  # read the image
            why += f"; figure on p{fig.page} may show it"
        return {"status": "refused", "why": why, "hits": hits}
    return {"status": "answered", "answer": out["value"],
            "cite": f"{cited.id} ({cited.modality}, {cited.source})",
            "unit": unit, "hits": hits}
