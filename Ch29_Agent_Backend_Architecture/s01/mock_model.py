# Stands in for the language model that plans each step of an
# invoice run. Rules replace the model; seconds() replaces its wait.
import json
import zlib

LIMIT = 5000.0
SECONDS = {"extract": 7.0, "match_po": 4.0, "approve": 1.0,
           "pay": 3.0, "finish": 1.0}     # typical model+tool time


def next_action(body, steps):
    """The next step, given the invoice and the steps done so far."""
    done = {s["action"]: s["output"] for s in steps}
    if "extract" not in done:
        return dict(action="extract", out=dict(
            invoice=body["invoice"], supplier=body["supplier"],
            amount=body["amount"], po=body["po"]))
    if "match_po" not in done:
        return dict(action="match_po", tool="match_po",
                    args=dict(po=body["po"], amount=body["amount"]))
    if not done["match_po"]["matched"]:
        return dict(action="finish", out=dict(result="po_mismatch"))
    if body["amount"] > LIMIT and "approve" not in done:
        return dict(action="approve", wait_for="approval over "
                    f"£{LIMIT:,.0f}")
    if done.get("approve", {}).get("decision") == "reject":
        return dict(action="finish", out=dict(result="rejected"))
    if "pay" not in done:
        return dict(action="pay", tool="pay", args=dict(
            invoice=body["invoice"], supplier=body["supplier"],
            amount=body["amount"]))
    return dict(action="finish", out=dict(result="paid"))


def seconds(action, run_key):
    """Seeded wait for one step: between 0.6x and 2.2x typical."""
    h = zlib.crc32(f"{action}|{run_key}".encode()) % 1000 / 1000
    return round(SECONDS[action] * (0.6 + 1.6 * h * h), 2)


def run_seconds(body, run_key):
    """Total wait if the whole run happened inside one request."""
    acts = ["extract", "match_po", "pay", "finish"]
    return sum(seconds(a, run_key) for a in acts)


if __name__ == "__main__":
    b = dict(invoice="T01-INV-00001", supplier="Arden Paper",
             amount=7200.0, po="PO-12345")
    steps = []
    while True:
        a = next_action(b, steps)
        print(a["action"], json.dumps(a.get("args", a.get("out", {}))))
        if a["action"] in ("finish", "approve"):
            break
        out = {"matched": True} if a["action"] == "match_po" else {}
        steps.append(dict(action=a["action"], output=a.get("out", out)))
