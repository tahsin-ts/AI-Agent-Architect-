# Step 7: 200 synthetic requests in a week; 30% of runs lose their
# worker once, at a random node, and the job queue restarts them.
# Counts outside effects and model calls in each design.
import random
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for, no_key
import po_agent
from crash import Crash

NODES = ["extract", "price", "approve", "issue_po", "notify"]
ITEMS = [("server", 1, 3), ("laptop", 1, 8), ("monitor", 2, 12),
         ("license", 5, 40)]

def requests(n=200, seed=7, rate=0.30):
    rnd = random.Random(seed); out = []
    for i in range(n):
        item, lo, hi = rnd.choice(ITEMS)
        qty = rnd.randint(lo, hi)
        crash = rnd.choice(NODES) if rnd.random() < rate else None
        out.append((f"req-{i:04d}", f"Please order {qty} {item}s",
                    crash))
    return out

def run_design(design, reqs, record=None):
    erp, mail = ERP(), Mail()
    po_agent.MODEL_CALLS[0] = 0
    yes = {"ok": True, "by": "manager"}
    crashes = 0
    for thread, text, crash_at in reqs:
        hit = [False]
        def fault(node, thread=thread, crash_at=crash_at, hit=hit):
            if record: record(thread, node)
            if node == crash_at and not hit[0]:
                hit[0] = True; raise Crash(node)
        def retry(job):
            nonlocal crashes
            for _ in range(5):
                try: return job()
                except Crash: crashes += 1
        if design == "A":
            retry(lambda: po_agent.run_plain(text, thread, erp, mail,
                                             lambda t: yes, fault))
            continue
        g = po_agent.build(erp, mail, key_for if design == "C"
                           else no_key)
        run = Runner(g, SqliteSaver(), fault).run
        r = retry(lambda: run(thread, {"request": text}))
        if r["status"] == "interrupted":
            retry(lambda: run(thread, resume=yes))
    need = sum(1 for _, x, _ in reqs if amount_of(x) > po_agent.LIMIT)
    return dict(pos=len(erp.pos),
                asks=sum(1 for to, _ in mail.outbox if to == "manager"),
                vendor=sum(1 for to, _ in mail.outbox if to != "manager"),
                crashes=crashes, needs_manager=need,
                model_calls=po_agent.MODEL_CALLS[0])

def amount_of(text):                     # ground truth, no model call
    import re
    m = re.search(r"(\d+)\s+([a-z]+?)s?\b", text.lower())
    return po_agent.CATALOG[m.group(2)][1] * int(m.group(1))

if __name__ == "__main__":
    reqs = requests()
    names = {"A": "plain function, queue retries it",
             "B": "graph + checkpointer",
             "C": "graph + checkpointer + keys"}
    n = len(reqs)
    print(f"requests: {n}, runs with one crash: "
          f"{sum(1 for r in reqs if r[2])}, over $5,000: "
          f"{sum(1 for _, x, _ in reqs if amount_of(x) > 5000)}")
    print(f"{'design':<37}{'POs':>9}{'asks':>9}{'vendor':>9}"
          f"{'model':>7}")
    for d in "ABC":
        r = run_design(d, reqs)
        print(f"{d}. {names[d]:<34}{r['pos']:>4} +{r['pos'] - n:<3}"
              f"{r['asks']:>4} +{r['asks'] - r['needs_manager']:<3}"
              f"{r['vendor']:>4} +{r['vendor'] - n:<3}"
              f"{r['model_calls']:>6}")
    print("+N = extra over one each; model = extraction calls"
          " (200 is one each)")
