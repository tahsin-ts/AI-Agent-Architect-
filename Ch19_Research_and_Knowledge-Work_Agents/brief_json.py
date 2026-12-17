"""The brief as JSON for the analysts' viewer (Step 5.8 input).
Not a listing: it reuses Q2-Q4 and writes out/brief.json."""
import json
from extract import load, extract_claims
from origins import origins
from verdict import verdict
from brief import LABEL, cite

docs = load()
by_id = {d["id"]: d for d in docs}
origin = origins(docs)
dtype = {d["id"]: d["type"] for d in docs}
claims = [c for d in docs for c in extract_claims(d)]

def ids(g):
    return cite([c["doc"] for c in g["claims"]], by_id,
                origin).strip("[]").split(", ")

lines = []
for attr, label in LABEL.items():
    cs = [c for c in claims if c["attr"] == attr]
    v, g, gs = verdict(cs, origin, dtype)
    row = {"verdict": v, "label": label}
    if v == "CONTESTED":
        row["values"] = [{"value": x["value"], "cites": ids(x),
                          "origins": len(x["origins"])} for x in gs]
    else:
        row.update(value=g["value"], cites=ids(g),
                   origins=len(g["origins"]), primary=g["primary"])
    if v == "SUPERSEDED":
        row["old"] = gs[1]["value"]
        row["old_as_of"] = gs[1]["newest"].isoformat()
    lines.append(row)
out = {"brief_id": "halden-01", "version": 1, "lines": lines}
json.dump(out, open("out/brief.json", "w"), indent=1)
print(json.dumps(out)[:300])
with open("ts/brief_data.ts", "w") as f:            # for the TS tests
    f.write("// Written by brief_json.py from out/brief.json.\n"
            "export const BRIEF = " + json.dumps(out, indent=1)
            + ";\n")
