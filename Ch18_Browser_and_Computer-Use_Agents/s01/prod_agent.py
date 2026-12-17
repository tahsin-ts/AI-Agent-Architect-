# Q4: the production agent - only what changed from agent.py.
import re
from datetime import date
from agent import act, wait_for, confirmed, snapshot

FIELDS = [("pickup date", "date"), ("pallets", "pallets"),
          ("reference", "ref")]

def booked_already(b, ref):
    """Idempotency: is this reference in the portal's bookings?"""
    for e in snapshot(b):
        if e["role"] == "table":
            m = re.search(r"(BF-\d+) " + re.escape(ref), e["value"]
                          + " " + e["node"].label())
            if m:
                return m.group(1)
    return None

def same_value(typed, shown):
    """A date field may reformat 2026-05-16 as 16/05/2026."""
    if shown == str(typed):
        return True
    m = re.fullmatch(r"(\d\d)/(\d\d)/(\d{4})", shown)
    return bool(m) and date(int(m[3]), int(m[2]), int(m[1])) \
        == date.fromisoformat(str(typed))

def no_overlay(b, log):
    """Wait for a loading dialog to go; never click it away."""
    ov = b.overlay()
    if ov and "data-gone" in ov.a:
        wait_for(b, lambda: not b.overlay())
        log.append(f"t={b.now:>5} waited   for '{ov.a['aria-label']}'")

def status_text(b):
    return " ".join(e["value"] for e in snapshot(b)
                    if e["role"] == "status")

def confirmed_new(b, before):
    """5.6 fix: a confirmation counts only if it is new."""
    st = confirmed(b)
    return st if st and st["value"] != before else None

def book_pickup(b, job, log):
    if any(e["type"] == "password" for e in snapshot(b)):
        return "stopped", "login required: hand to session layer"
    if ref := booked_already(b, job["ref"]):
        return "ok", ref + " (already booked, nothing done)"
    no_overlay(b, log)
    try:
        for want, key in FIELDS:
            act(b, log, "fill", "textbox", want, job[key],
                same=same_value)
        before = status_text(b)
        act(b, log, "click", "button", "book pickup")
    except (LookupError, PermissionError, AssertionError) as e:
        return "stopped", f"{type(e).__name__}: {e}"
    if st := wait_for(b, lambda: confirmed_new(b, before)):
        log.append(f"t={b.now:>5} verified '{st['value']}'")
        return "ok", re.search(r"BF-\d+", st["value"]).group(0)
    b.reload()                       # never rebook blind: look first
    if ref := booked_already(b, job["ref"]):
        return "ok", ref + " (found after reload)"
    return "unconfirmed", "not in bookings: a person checks"
