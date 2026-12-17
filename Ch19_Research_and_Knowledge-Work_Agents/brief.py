"""Q4. The verification stage inside Diligence Desk's research loop.
Search and the writer are MOCKS; origins and verdicts are real."""
from extract import load, extract_claims
from origins import origins
from verdict import verdict, naive, fmt

RANK = {"primary": 0, "analyst": 1, "news": 2,
        "blog": 3, "forum": 4, "aggregator": 5}
LABEL = {"revenue_fy2025": "Fiscal 2025 revenue (USD m)",
         "cell_capacity": "Cell capacity (GWh)",
         "ceo": "Chief executive",
         "recall_units": "Units recalled",
         "employees": "Employees"}

def mock_search(corpus, query):
    """MOCK search: keyword match over the corpus, newest first."""
    words = query.lower().split()
    hits = [d for d in corpus
            if any(w in d["text"].lower() for w in words)]
    return sorted(hits, key=lambda d: d["date"], reverse=True)

def cite(doc_ids, by_id, origin):
    """One citation per origin: its most authoritative document."""
    best = {}
    def key(d):                      # rank first, newest wins a tie
        return RANK[d["type"]], -int(d["date"].replace("-", ""))
    for i in doc_ids:
        d, o = by_id[i], origin[i]
        if o not in best or key(d) < key(best[o]):
            best[o] = d
    return "[" + ", ".join(sorted(d["id"] for d in best.values())) + "]"

def write_line(attr, v, g, gs, by_id, origin):
    """MOCK writer: one fixed template per verdict."""
    def ids(grp):
        return cite([c["doc"] for c in grp["claims"]], by_id, origin)
    head = f"{LABEL[attr]}: "
    if v == "VERIFIED":
        rest = [x for x in gs if x is not g]
        tail = f"; one outlier says {fmt(rest[0]['value'])}" \
            if rest else ""
        return head + f"{fmt(g['value'])} {ids(g)}" + tail
    if v == "SUPERSEDED":
        old = gs[1]
        return head + (f"{fmt(g['value'])} {ids(g)}; "
                       f"{fmt(old['value'])} was last reported "
                       f"in {old['newest']:%b %Y}")
    if v == "CONTESTED":
        return head + "sources disagree: " + " vs ".join(
            f"{fmt(x['value'])} {ids(x)}" for x in gs)
    return head + f"{fmt(g['value'])} {ids(g)}, one source only"

def research(corpus, queries, verify=True):
    seen = {}
    for q in queries:
        for d in mock_search(corpus, q):
            seen[d["id"]] = d
    docs = list(seen.values())
    claims = [c for d in docs for c in extract_claims(d)]
    origin = origins(docs)
    dtype = {d["id"]: d["type"] for d in docs}
    lines = []
    for attr in LABEL:
        cs = [c for c in claims if c["attr"] == attr]
        if not cs:
            continue
        if verify:
            v, g, gs = verdict(cs, origin, dtype)
            lines.append((v, write_line(attr, v, g, gs,
                                        seen, origin)))
        else:                                  # the old brief
            v, val, n = naive(cs)
            top = sorted({c["doc"] for c in cs
                          if c["value"] == val})[:3]
            lines.append((v, f"{LABEL[attr]}: {fmt(val)} "
                             f"[{', '.join(top)}]"))
    return len(docs), len(set(origin.values())), lines

QUERIES = ["Halden revenue", "Halden GWh capacity",
           "Halden recall", "Halden employs"]

if __name__ == "__main__":
    corpus = load()
    for mode in (False, True):
        n, k, lines = research(corpus, QUERIES, verify=mode)
        print(f"NEW: verified by origin, {n} documents, {k} origins"
              if mode else f"OLD: most documents wins, {n} documents")
        for v, line in lines:
            print(f"  {v:13s} {line}")
        print()
