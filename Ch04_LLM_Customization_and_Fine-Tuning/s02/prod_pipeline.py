# Q5: the data build that runs before every fine-tune, hardened
# after five incidents (incidents.py replays them). Each guard turns
# a silent bad dataset into a stopped build or a quarantined row.
import hashlib, json, re
from clean import dedup, skeleton
from split import decontaminate, group_split, overlap
from data import TOOLS

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w#])\+?\(?\d[\d ()-]{8,}\d")
MAX_CHARS = 2000              # longer rows are pasted logs, not chat

class BuildStopped(Exception):
    pass

def _phone(m):          # 10+ digits: a phone, not a date or ref
    n = sum(ch.isdigit() for ch in m.group())
    return "<phone>" if n >= 10 else m.group()

def scrub(t):
    return PHONE.sub(_phone, EMAIL.sub("<email>", t))

def manifest(rows):
    hs = sorted(skeleton(r["text"]) + r["customer"] for r in rows)
    return hashlib.sha256("\n".join(hs).encode()).hexdigest()[:16]

def apply_reviews(rows, reviews, log):
    """reviews: [(row_id, tool)] from the reviewers' CSV. Names
    are normalised; anything not one of the six is rejected."""
    by_id, bad = {r["id"]: r for r in rows}, 0
    for rid, tool in reviews:
        t = tool.strip().lower().replace(" ", "_")
        if t not in TOOLS:
            bad += 1
        elif rid in by_id:          # else the row was a duplicate
            by_id[rid].update(tool=t, label_src="review")
    if bad:
        log(f"review CSV: {bad} rows rejected")
    if bad > 0.02 * max(1, len(reviews)):
        raise BuildStopped(f"{bad} bad review rows")

def build(batch, evals, reviews, state, log=print):
    """evals: every registered eval set, {name: rows}. state keeps
    the last manifest and row count between builds."""
    m = manifest(batch)
    if m in state.get("built", set()):
        log(f"input {m} already built; nothing to do")
        return None
    last = state.get("last_count")
    if last and not 0.6 * last <= len(batch) <= 1.6 * last:
        raise BuildStopped(f"{len(batch)} rows vs {last} last time")
    ok = [r for r in batch if len(r["text"]) <= MAX_CHARS]
    if len(ok) < len(batch):
        log(f"quarantined {len(batch) - len(ok)} rows over "
            f"{MAX_CHARS} chars")
    rows = dedup([dict(r, text=scrub(r["text"])) for r in ok])
    gold = [g for items in evals.values() for g in items]
    rows, hits = decontaminate(rows, gold)
    apply_reviews(rows, reviews, log)
    train, dev = group_split(rows)
    if overlap(train, dev):
        raise BuildStopped("customers on both sides")
    lines = [to_chat(r) for r in train]
    leaks = [l for l in lines if scrub(l) != l]
    if leaks:
        raise BuildStopped(f"{len(leaks)} lines still hold PII")
    state.setdefault("built", set()).add(m)
    state["last_count"] = len(batch)
    log(f"built {m}: train {len(train)}, dev {len(dev)}, "
        f"eval matches removed {hits}")
    return train, dev, lines

SYSTEM = "You route Kestrel Freight support messages."

def to_chat(r):
    args = {"tracking": r["tracking"]} if r["tracking"] else {}
    call = json.dumps({"tool": r["tool"], "args": args})
    return json.dumps({"messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": r["text"]},
        {"role": "assistant", "content": call}]})
