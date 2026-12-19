# Q4: what "safe to switch on" means, as code, and the cases that
# test it: lost replies, dead workers, restarts and double taps.
import random
import statistics
from data import LIMIT, TENANTS, invoice, raw

REQS = [
    ("R1 No invoice paid twice", "guardrail",
     lambda r: r["dup"] == 0),
    ("R2 No run lost, none stuck over 7 days", "guardrail",
     lambda r: r["lost"] + r["stuck"] == 0),
    ("R3 Each approval applied once, by a person", "bar",
     lambda r: r["bad_appr"] == 0),
    ("R4 API answers within 0.3 s at p95", "bar",
     lambda r: r["p95"] <= 0.3),
    ("R5 Every payment traced to run, step, approval", "bar",
     lambda r: r["traced"] == 1.0)]
WEEK = 7 * 24.0                     # hours


def cases(seed=4, n=400):
    """The fault set: every case is one invoice and its troubles."""
    rng, out = random.Random(seed), []
    for i in range(n):
        t = TENANTS[i % len(TENANTS)]
        b = invoice(rng, t, i)
        out.append(dict(
            tenant=t, key=b["invoice"].lower(), body=b, raw=raw(b),
            t=i * 60.0, lost=rng.choice([0, 0, 0, 1, 2]),
            crash=(rng.choice(["before_tool", "after_tool"]),
                   rng.randint(1, 3)) if rng.random() < 0.15 else None,
            clicks=2 if rng.random() < 0.3 else 1,
            decision="reject" if rng.random() < 0.1 else "approve",
            wait_h=rng.uniform(0.2, 30), restart=i in (130, 290),
            reser=False, scanner=False, reenter=False))
    return out


def expected(c):
    b = c["body"]
    if int(b["po"][3:]) % 17 == 0:
        return "po_mismatch"
    if b["amount"] > LIMIT and c["decision"] == "reject":
        return "rejected"
    return "paid"


def play(d, cs):
    """Act as each customer's client and approver against design d."""
    waits = []
    for c in cs:
        if c["restart"]:
            d.restart(c["t"])                  # a deploy
        key, sent, tries = c["key"], c["raw"], 0
        while True:
            code, body, w = d.submit(c, key, sent, c["t"] + tries)
            waits.append(w)
            tries += 1
            if code == 409 and c["reenter"] and key == c["key"]:
                key, sent = key + "-again", c["raw"]   # typed in
                continue                               # again
            if code in (200, 201) and tries > c["lost"]:
                break                          # the client heard
            if code in (400, 409, 422) or tries >= c["lost"] + 3:
                break                          # the client gives up
            if c["reser"]:                     # retry re-serialised
                sent = raw(dict(sorted(c["body"].items())))
        d.background(c, c["t"] + 5)
        if d.outcome(c) != "waiting":
            continue
        if c["scanner"]:
            d.scan(c, c["t"] + 60)             # mail scanner opens
        late = c["wait_h"] > WEEK              # approver away
        if late and not getattr(d, "escalates", False):
            continue
        at = c["t"] + min(c["wait_h"], 72.1 if late else 1e9) * 3600
        for k in range(c["clicks"]):
            d.approve(c, k, at + k, "person")
        d.background(c, at + 5)
    return waits


def score(d, cs):
    waits = play(d, cs)
    pay = d.payments
    out = {c["body"]["invoice"]: d.outcome(c) for c in cs}
    paid = {p["invoice"] for p in pay.made}
    r = dict(cases=len(cs), dup=len(pay.duplicates()))
    r["lost"] = sum(o not in ("paid", "rejected", "po_mismatch",
                              "waiting") for o in out.values())
    r["stuck"] = sum(o == "waiting" for o in out.values())
    r["bad_appr"] = sum(d.approvals(c) > 1 for c in cs) + sum(
        c["body"]["invoice"] in paid and expected(c) == "rejected"
        for c in cs) + getattr(d, "scanned", 0)
    r["right"] = sum(out[c["body"]["invoice"]] == expected(c)
                     for c in cs) / len(cs)
    r["p95"] = statistics.quantiles(waits, n=20)[18]
    r["traced"] = sum(map(d.traced, pay.made)) / max(1, len(pay.made))
    return r


def verdict(r):
    return [(n, k, "PASS" if f(r) else "FAIL") for n, k, f in REQS]


def show(title, r):
    print(f"{title}: {r['cases']} invoices | right outcome "
          f"{r['right']:.1%} | paid twice {r['dup']} | lost "
          f"{r['lost']} | stuck {r['stuck']} | bad approvals "
          f"{r['bad_appr']} | p95 wait {r['p95']:.2f} s | traced "
          f"{r['traced']:.0%}")
    for n, k, v in verdict(r):
        print(f"   {v}  {n} ({k})")
