# Q3: crash the worker on purpose and count what happened twice.
# The worker dies after a node returns, before its checkpoint.
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for, no_key
import po_agent

class Crash(Exception): pass

def dies_once_at(target):
    hit = [False]
    def fault(node):
        if node == target and not hit[0]:
            hit[0] = True; raise Crash(node)
    return fault

def until_done(job):                     # the job queue: retry
    for attempt in range(5):
        try: return job()
        except Crash: continue

def trial(design, crash_at, request="Order 2 servers for the lab"):
    erp, mail, thread = ERP(), Mail(), "req-0417"
    yes = {"ok": True, "by": "j.okafor"}
    fault = dies_once_at(crash_at)
    if design == "A":                    # plain function
        until_done(lambda: po_agent.run_plain(
            request, thread, erp, mail, lambda t: yes, fault))
    else:
        key = key_for if design == "C" else no_key
        g = po_agent.build(erp, mail, key)
        run = Runner(g, SqliteSaver(), fault).run
        first = until_done(lambda: run(thread, {"request": request}))
        if first["status"] == "interrupted":
            until_done(lambda: run(thread, resume=yes))
    asks = sum(1 for to, _ in mail.outbox if to == "manager")
    vendor = sum(1 for to, _ in mail.outbox if to == "Fabrikam")
    return {"pos": len(erp.pos), "asks": asks, "vendor_mail": vendor}

if __name__ == "__main__":
    print(f"{'crash after':<12}" + "".join(
        f"{d + ' po/ask/mail':>16}" for d in "ABC"))
    for node in ["extract", "price", "approve", "issue_po", "notify"]:
        row = [trial(d, node) for d in "ABC"]
        print(f"{node:<12}" + "".join(
            f"{r['pos']:>8}/{r['asks']}/{r['vendor_mail']:<5}"
            for r in row))
