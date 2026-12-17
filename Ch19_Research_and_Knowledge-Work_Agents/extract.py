"""MOCK claim extractor: fixed patterns stand in for an LLM that returns
claims as JSON (entity, attribute, value, unit, date, quote)."""
import json, re, os

HERE = os.path.dirname(os.path.abspath(__file__))
PATTERNS = {
    "revenue_fy2025": (r"revenue of (?:about |around )?\$([\d.]+) million",
                       "USD m"),
    "cell_capacity": (r"([\d.]+) GWh", "GWh"),
    "employees": (r"employs (?:about |roughly )?([\d,]+) people", "people"),
    "ceo": (r"[Cc]hief executive,? (?:since the founding,? )?"
            r"([A-Z][a-z]+ [A-Z][a-z]+)|([A-Z][a-z]+ [A-Z][a-z]+), "
            r"chief executive", "name"),
    "recall_units": (r"recall(?:ing|ed)?(?: of)? ([\d,]+) (?:battery )?units",
                     "units"),
}

def extract_claims(doc):
    out = []
    for attr, (pat, unit) in PATTERNS.items():
        m = re.search(pat, doc["text"])
        if not m:
            continue
        raw = next(g for g in m.groups() if g)
        val = raw if unit == "name" else float(raw.replace(",", ""))
        out.append({"doc": doc["id"], "attr": attr, "value": val,
                    "unit": unit, "as_of": doc["date"], "quote": m.group(0)})
    return out

def load(path=None):
    return json.load(open(path or os.path.join(HERE, "corpus.json")))

if __name__ == "__main__":
    docs = load()
    claims = [c for d in docs for c in extract_claims(d)]
    print(f"{len(docs)} documents -> {len(claims)} claims")
