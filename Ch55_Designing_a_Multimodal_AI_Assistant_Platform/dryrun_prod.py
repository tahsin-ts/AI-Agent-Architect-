"""State behind the Step 5.5 dry run: bulletin SB-2026-07 (AH-200
rev B), worker w1 killed after 2 pages, w2 resumes."""
from corpus import DOCS, AH200_B, ocr, caption
from guards import Clock
from prod_ingest import Worker, enqueue
from incidents import Flaky
from store import connect

clock, db = Clock(), connect()
w1 = Worker("w1", db, clock, Flaky(ocr), Flaky(caption))
docs = {}
for d in DOCS:
    docs[(d["id"], d["rev"])] = d; enqueue(db, d)
while w1.run(docs): pass
print("before: cache rows", db.execute("SELECT COUNT(*) FROM cache")
      .fetchone()[0], "| w1 calls", w1.calls)
docs[(AH200_B["id"], "B")] = AH200_B; enqueue(db, AH200_B)
w1.calls = {k: 0 for k in w1.calls}
job = lambda: db.execute("SELECT state, owner, lease_until, tries FROM "
                         "jobs WHERE rev='B'").fetchone()
pages = lambda: [r[0] for r in db.execute(
    "SELECT page FROM done_pages WHERE rev='B' ORDER BY page")]
print("t=%.1f w1.run ->" % clock.now(), w1.run(docs, crash_after=2))
print("   job", job(), "| done pages", pages(), "| w1 calls", w1.calls)
print("   revisions", db.execute("SELECT rev, state FROM revisions "
      "WHERE doc='AH-200-SM'").fetchall())
clock.sleep(30)
w2 = Worker("w2", db, clock, Flaky(ocr), Flaky(caption))
print("t=%.1f w2.claim ->" % clock.now(), w2.claim())
clock.sleep(31)
real = w2.perceive
def spy(page):
    before = dict(w2.calls)
    out = real(page)
    print(f"   perceive page {page['page']}: " + ", ".join(
        f"{k} +{w2.calls[k] - before[k]}" for k in w2.calls
        if w2.calls[k] != before[k]) or "   none")
    return out
w2.perceive = spy
print("t=%.1f w2.run ->" % clock.now(), w2.run(docs))
print("   job", job(), "| done pages", pages())
print("   revisions", db.execute("SELECT rev, state FROM revisions "
      "WHERE doc='AH-200-SM'").fetchall())
print("   chunks rev B", db.execute("SELECT COUNT(*) FROM chunks WHERE "
      "doc='AH-200-SM' AND rev='B'").fetchone()[0], "| capacitor row:",
      db.execute("SELECT text FROM chunks WHERE id="
                 "'AH-200-SM.B-p14-e0-r1'").fetchone()[0])
