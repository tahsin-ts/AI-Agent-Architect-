# Step 5.6: debugging from real logs. Release v1.4 adds a reorder
# path: when a vendor cancels, the run switches to the backup
# vendor and issues a second PO. The idempotency key stayed
# "thread:po", so the second create_po returns the cancelled PO.
import random, sys
from minigraph import Graph, END, Runner, SqliteSaver
from effects import ERP, Mail
import po_agent

from key_fix import key_v14, key_fix, make_issue_po, reorder
LOG = []

class CancellingERP(ERP):
    # the vendor cancels some POs a day later (out of stock)
    def __init__(self): super().__init__(); self.status = {}
    def create_po(self, *a, **kw):
        po = super().create_po(*a, **kw)
        self.status.setdefault(po, "open")
        return po
    def cancel(self, po): self.status[po] = "cancelled"
    def vendor_of(self, po):
        return next(p["vendor"] for p in self.pos if p["po"] == po)

def build_v14(erp, mail, key, cancels):
    issue_po = make_issue_po(erp, key, LOG)
    def confirm(s, ctx):
        if s["rev"] == 0 and ctx.thread in cancels:
            erp.cancel(s["po"])
            LOG.append(f"confirm  thread={ctx.thread} {s['po']} "
                       f"cancelled by {s['vendor']}")
            return {"cancelled": True}
        return {"cancelled": False}
    def notify(s, ctx):
        mail.send(s["vendor"], f"{s['po']}: {s['qty']} {s['item']}")
        LOG.append(f"notify   thread={ctx.thread} to={s['vendor']} "
                   f"po={s['po']}")
        return {}
    g = po_agent.build(erp, mail)          # reuse extract..approve
    g.version = "1.4"
    for n, f in [("issue_po", issue_po), ("confirm", confirm),
                 ("reorder", reorder), ("notify", notify)]:
        g.node(n, f)
    g.edge("issue_po", "confirm")
    g.route("confirm",
            lambda s: "reorder" if s["cancelled"] else "notify")
    g.edge("reorder", "issue_po")
    return g

def month(key, n=60, seed=3):
    rnd = random.Random(seed)
    erp, mail = CancellingERP(), Mail()
    threads = [f"req-{2000 + i}" for i in range(n)]
    cancels = {t for t in threads if rnd.random() < 0.10}
    run = Runner(build_v14(erp, mail, key, cancels), SqliteSaver()).run
    for t in threads:
        item = rnd.choice(["laptop", "monitor", "license"])
        qty = rnd.randint(1, 3)
        run(t, {"request": f"Order {qty} {item}s", "rev": 0})
    return erp, mail, cancels

def check(erp, mail):
    # mailed PO numbers whose ERP row is another vendor or cancelled
    bad = []
    for to, text in mail.outbox:
        po = text.split(":")[0]
        if erp.vendor_of(po) != to or erp.status[po] != "open":
            bad.append((po, to, erp.vendor_of(po), erp.status[po]))
    return bad

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "bug"
    erp, mail, cancels = month(key_v14 if which == "bug" else key_fix)
    if which == "bug":
        for line in LOG:
            if any(t in line for t in sorted(cancels)[:2]): print(line)
        print("...")
    bad = check(erp, mail)
    print(f"{which}: orders 60, vendor cancelled {len(cancels)}, "
          f"POs in ERP {len(erp.pos)}, open {sum(v == 'open' for v in erp.status.values())}, "
          f"mailed POs that are wrong {len(bad)}")
    for b in bad[:3]:
        print(f"   {b[0]} mailed to {b[1]}, ERP says {b[2]}, {b[3]}")
