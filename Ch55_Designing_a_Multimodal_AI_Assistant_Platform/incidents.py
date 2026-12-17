# Five incidents run against prod_ingest.py, then the eval again.
# The services are fakes that fail on a schedule; nothing random
# except the jitter, which is seeded.
from corpus import (DOCS, AH200_B, AH250, NORTHGATE, DEALER,
                    ocr as real_ocr, caption as real_caption)
from guards import Clock, Retryable
from ingest import Chunk, embed
from prod_ingest import Worker, enqueue
from questions import QUESTIONS
from store import connect
import rag

class Flaky:
    """Wraps a service; fails with 429 on the call numbers given."""
    def __init__(self, fn, fail_on=(), down=False):
        self.fn, self.fail_on, self.down, self.n = fn, fail_on, down, 0
    def __call__(self, x):
        self.n += 1
        if self.down or self.n in self.fail_on:
            raise Retryable("429 Too Many Requests" if not self.down
                            else "503 vision model unavailable")
        return self.fn(x)

class DbStore:
    """What rag.answer reads: live chunks straight from SQLite."""
    def __init__(self, db): self.db = db
    def live(self, tenant="*"):
        rows = self.db.execute(
            "SELECT c.id, c.text, c.doc, d.model, c.rev, "
            "COALESCE(d.owner, '*'), c.page, c.modality, c.source "
            "FROM chunks c JOIN revisions r ON r.doc=c.doc AND "
            "r.rev=c.rev JOIN documents d ON d.id=c.doc WHERE "
            "r.state='active' AND (d.owner IS NULL OR EXISTS (SELECT "
            "1 FROM doc_access a WHERE a.doc=d.id AND a.tenant=?))",
            (tenant,)).fetchall()
        return [Chunk(*r, vec=embed(r[1])) for r in rows]

def ask(store, text, q, tenant="*"):
    base = next(x for x in QUESTIONS if x["id"] == q)
    r = rag.answer(store, dict(base, text=text, photo=None,
                               voice=None), tenant)
    return r.get("answer") or "REFUSE (" + r["why"][:40] + ")"

if __name__ == "__main__":
    clock, db = Clock(), connect()
    store = DbStore(db)
    ocr = Flaky(real_ocr, fail_on=(1, 2, 3))      # a 429 storm
    vlm = Flaky(real_caption)
    w1 = Worker("w1", db, clock, ocr, vlm)
    docs = {}
    def add(d):
        docs[(d["id"], d["rev"])] = d
        enqueue(db, d)

    print("1. First load with a 429 storm on OCR")
    for d in DOCS:
        add(d)
    while (r := w1.run(docs)):
        print(f"   {r}; t={clock.now():.2f}s")
    for e in w1.events:
        print("    ", e)
    print(f"   calls {w1.calls}; OCR attempts {ocr.n}")

    print("2. Bulletin SB-2026-07: AH-200 rev B, worker killed")
    add(AH200_B)
    print("   w1:", w1.run(docs, crash_after=2))
    st = db.execute("SELECT rev, state FROM revisions WHERE "
                    "doc='AH-200-SM'").fetchall()
    print(f"   revisions {st}; capacitor answer now: "
          f"{ask(store, 'fan motor capacitor for the AH-200', 'Q10')}")
    clock.sleep(61)                           # lease runs out
    w2 = Worker("w2", db, clock, ocr, vlm)
    print("   w2:", w2.run(docs))
    print(f"   w2 calls {w2.calls} (pages 10-11 came from checkpoint)")
    print(f"   capacitor answer now: "
          f"{ask(store, 'fan motor capacitor for the AH-200', 'Q10')}")

    print("3. AH-250 manual arrives during a vision outage")
    vlm.down = True
    add(AH250)
    for _ in range(3):
        print("   ", w2.run(docs), f"t={clock.now():.1f}s")
        clock.sleep(31)
    print(f"   AH-250 torque: "
          f"{ask(store, 'torque for the compressor mounting bolts on the AH-250', 'Q9')}")
    vlm.down = False                          # outage over: replay
    with db:
        db.execute("UPDATE jobs SET state='queued', tries=0 "
                   "WHERE state='dead'")
    print("    replay:", w2.run(docs))
    print(f"   AH-250 torque: "
          f"{ask(store, 'torque for the compressor mounting bolts on the AH-250', 'Q9')}")

    print("4. Dealer note with an instruction in its OCR text")
    add(DEALER)
    print("   ", w2.run(docs))
    for row in db.execute("SELECT doc, reason, substr(text, 1, 60) "
                          "FROM quarantine"):
        print("    quarantined:", row)
    print(f"   AH-200 torque: "
          f"{ask(store, 'torque for the compressor mounting bolts on the AH-200', 'Q1')}")

    print("5. Northgate's private site notes")
    add(NORTHGATE)
    print("   ", w2.run(docs))
    for t in ("aurora", "northgate"):
        n = sum(c.doc == "NG-SITE" for c in store.live(t))
        print(f"    tenant {t}: {n} Northgate chunks visible")

    print("Gold set after all five incidents:")
    ok = wrong = 0
    for q in QUESTIONS:
        r = rag.answer(store, q)
        a = r.get("answer") or "REFUSE"
        gold = "20 Nm" if q["id"] == "Q9" else q["gold"]
        ok += a == gold
        wrong += a not in (gold, "REFUSE")
    print(f"    correct {ok}/11, confident wrong {wrong} "
          f"(Q9 now answerable: AH-250 manual loaded)")
    print("Jobs:", db.execute("SELECT doc, rev, state, tries FROM "
                              "jobs").fetchall())
