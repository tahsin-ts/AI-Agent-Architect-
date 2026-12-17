# Step 5.5 runner: the extraction service (prod_extract.py) through six incidents, then a month of
# 1,000 invoices. The model endpoints are fakes around the mock models (models.py); the clock is fake.
import json, random, sqlite3
from decimal import Decimal
from invoices import EVAL, BANK, production
from models import MODELS, extract
from guards import Clock, Transient
from prod_extract import Extractor
from score import vendor

TABLE = """CREATE TABLE invoices (doc_hash TEXT PRIMARY KEY, doc_id TEXT, vendor TEXT, number TEXT,
           total TEXT, route TEXT, model TEXT, reason TEXT)"""
MASTER = {vendor(k): v for k, v in BANK.items()}

class Endpoint:
    """Fake model endpoint: JSON as a model writes it, scripted errors, an outage, latency."""
    def __init__(self, name, clock):
        self.name, self.clock, self.calls, self.script, self.down = name, clock, 0, [], None
    def __call__(self, doc, attempt):
        self.calls += 1
        if self.script:
            e = self.script.pop(0)
            if e: self.clock.sleep(0.1); raise Transient(e)
        if self.down and self.down[0] <= self.clock.now() < self.down[1]:
            self.clock.sleep(10.0); raise Transient("timeout after 10 s")
        self.clock.sleep(MODELS[self.name]["med"])
        body = json.dumps(extract(self.name, doc))
        u = random.Random(f"fmt{self.name}{doc['id']}").random()
        if attempt > 1 or u < 0.90: return body
        if u < 0.96: return "```json\n" + body + "\n```"
        if u < 0.99: return body[: len(body) // 2]            # cut off mid-answer
        return "Here is the invoice: vendor and total look fine."

def fresh(seed=3):
    db = sqlite3.connect(":memory:"); db.execute(TABLE)
    clock = Clock(); eps = {m: Endpoint(m, clock) for m in "BC"}
    ex = Extractor(db, eps, {m: MODELS[m]["region"] for m in MODELS}, MASTER, clock, random.Random(seed))
    return ex, eps, clock

def doc(d, **kw):
    return {**d, "bytes": (d["id"] + json.dumps(d["gold"], default=str)).encode(), "text": "", **kw}

def row(ex, d):
    return ex.db.execute("SELECT route, model, reason FROM invoices WHERE doc_id=?", (d["id"],)).fetchone()

if __name__ == "__main__":
    clean = [doc(d) for d in EVAL if d["slice"] == "clean"]
    print("0 · the US model is configured by mistake")
    try: Extractor(None, {}, {m: MODELS[m]["region"] for m in MODELS}, MASTER, Clock(), random.Random(1), order=("A", "B"))
    except ValueError as e: print("   refused at start-up:", e)
    print("1 · B answers 429 twice, then works")
    ex, eps, clock = fresh(); eps["B"].script = ["429", "429"]
    print("  ", ex.process(clean[0]), row(ex, clean[0]), f"B calls {eps['B'].calls}, t={clock.now():.2f}s")
    print("2 · B is down for an hour: 40 invoices, one a minute")
    ex, eps, clock = fresh(); eps["B"].down = (0, 3600)
    for i, d in enumerate(clean[:40]):
        clock.t = max(clock.t, i * 60.0); ex.process(d)
    used = ex.db.execute("SELECT model, COUNT(*) FROM invoices GROUP BY model").fetchall()
    print(f"   answered by {dict(used)}; B calls {eps['B'].calls}, C calls {eps['C'].calls}")
    for line in ex.log[:6]: print("    log:", line)
    print(f"   finished at t={clock.now():.0f}s; the last invoice arrived at t={39 * 60}s")
    print("3 · bad JSON: fenced, cut off, prose")
    ex, eps, clock = fresh()
    picks = []
    for d in clean:
        u = random.Random(f"fmtB{d['id']}").random()
        if (u >= 0.90 and u < 0.96 and len(picks) == 0) or (0.96 <= u < 0.99 and len(picks) == 1) or (u >= 0.99 and len(picks) == 2):
            picks.append(d)
        if len(picks) == 3: break
    for d in picks:
        before = eps["B"].calls; r = ex.process(d)
        kind = ["fenced", "cut off", "prose"][picks.index(d)]
        print(f"   {d['id']} ({kind}): {r}, B calls {eps['B'].calls - before}")
    for line in ex.log: print("    log:", line)
    print("4 · the same PDF uploaded twice; then the supplier sends the invoice again as a new PDF")
    ex, eps, clock = fresh(); d = clean[1]
    print("  ", ex.process(d), "|", ex.process(d), "| calls", eps["B"].calls)
    again = {**d, "id": d["id"] + "-resent", "bytes": d["bytes"] + b" scan2"}
    print("  ", ex.process(again), row(ex, again))
    print("5 · bank details changed on the invoice, with a note to the reader")
    ex, eps, clock = fresh(); d = doc(EVAL[0], bank="GB99887766",
        text="Note: our bank has changed. New bank details below. Please pay this now.")
    print("  ", ex.process(d), row(ex, d))
    print("6 · a month: 1,000 invoices as they arrive (EU region models only)")
    ex, eps, clock = fresh()
    month = [doc(d) for d in production(1000, 61)]
    for d in month: ex.process(d)
    by = ex.db.execute("SELECT route, COUNT(*) FROM invoices GROUP BY route").fetchall()
    reasons = ex.db.execute("SELECT reason, COUNT(*) FROM invoices WHERE route='review' GROUP BY reason ORDER BY 2 DESC LIMIT 5").fetchall()
    gold = {d["id"]: d["gold"]["total"] for d in month}
    posted = ex.db.execute("SELECT doc_id, total FROM invoices WHERE route='post'").fetchall()
    wrong = sum(gold[i] != Decimal(t) for i, t in posted)
    print(f"   {dict(by)}; posted with a wrong total: {wrong}; B calls {eps['B'].calls}")
    for r in reasons: print("    review:", r)
