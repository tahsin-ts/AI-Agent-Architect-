# Q2: ground, wait, act, verify - and refuse what was not asked.
import re
from minibrowser import Browser, NotInteractable, Intercepted
from snapshot import snapshot

DESTRUCTIVE = {"cancel", "delete", "remove", "void"}
SAFE_DISMISS = {"accept all", "close", "dismiss", "got it"}

def ground(snap, role, want):
    """Mock of the model's choice: all intent words in the name."""
    words = set(want.lower().split())
    hits = [e for e in snap if e["role"] == role
            and words <= set(e["name"].lower().split())]
    hits.sort(key=lambda e: len(e["name"]))
    if len(hits) > 1 and len(hits[0]["name"]) == len(hits[1]["name"]):
        raise LookupError(f"ambiguous {role} '{want}'")
    return hits[0] if hits else None

def wait_for(b, fn, timeout=8000, step=100):
    """Poll a condition on the clock instead of a fixed sleep."""
    start = b.now
    while not (r := fn()) and b.now - start < timeout:
        b.sleep(step)
    return r

def same(typed, shown):
    return shown == str(typed)

def act(b, log, op, role, want, text=None, same=same):
    el = wait_for(b, lambda: ground(snapshot(b), role, want))
    if not el:
        raise LookupError(f"no {role} '{want}' after waiting")
    name = set(el["name"].lower().split())
    if op == "click" and DESTRUCTIVE & name - set(want.split()):
        raise PermissionError(f"refused destructive '{el['name']}'")
    for attempt in (1, 2):
        try:
            if op == "fill":
                b.type(el["node"], text)
            else:
                b.click(el["node"])
            break
        except Intercepted:          # dismiss a known overlay, once
            d = next(e for e in snapshot(b) if e["role"] == "button"
                     and e["name"].lower() in SAFE_DISMISS)
            log.append(f"t={b.now:>5} dismiss  '{d['name']}'")
            b.click(d["node"])
    if op == "fill" and not same(text, el["node"].value):
        raise AssertionError(f"{want} holds '{el['node'].value}'")
    log.append(f"t={b.now:>5} {op:<8} {el['ref']} '{el['name']}'"
               + (f" = {text}" if text else ""))

def confirmed(b):
    return next((e for e in snapshot(b) if e["role"] == "status"
                 and "booked" in e["value"].lower()), None)

def book_pickup(b: Browser, job, log):
    try:
        act(b, log, "fill", "textbox", "pickup date", job["date"])
        act(b, log, "fill", "textbox", "pallets", job["pallets"])
        act(b, log, "fill", "textbox", "reference", job["ref"])
        act(b, log, "click", "button", "book pickup")
        st = wait_for(b, lambda: confirmed(b))
        if not st:
            return "unconfirmed", "no confirmation; check first"
        log.append(f"t={b.now:>5} verified '{st['value']}'")
        return "ok", re.search(r"BF-\d+", st["value"]).group(0)
    except (LookupError, PermissionError, AssertionError,
            NotInteractable) as e:
        return "stopped", f"{type(e).__name__}: {e}"
