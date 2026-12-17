# Tests for Steps 5.5 to 5.7. python3 test_prod.py
import random
from corpus import DOCS, AH200_B, AH250, DEALER, NORTHGATE
from corpus import ocr, caption
from guards import Clock, Retryable, Fatal, Open, Breaker, Bucket
from guards import retry
from prod_ingest import Worker, enqueue
from incidents import Flaky, DbStore
from store import connect
from ingest import Store
from questions import QUESTIONS
import debug_rev, longctx, compare_designs, rag

def fails(n, exc=Retryable):
    box = {"n": 0}
    def f():
        box["n"] += 1
        if box["n"] <= n: raise exc("429")
        return "ok"
    return f, box

def t01():                       # waits stay under the cap
    c = Clock(); f, b = fails(3)
    out, log = retry(f, c, rng=random.Random(1))
    assert out == "ok" and b["n"] == 4 and c.now() <= 0.5 + 1 + 2
def t02():                       # a 400 is never retried
    c = Clock(); f, b = fails(5, Fatal)
    try: retry(f, c); assert False
    except Fatal: assert b["n"] == 1
def t03():                       # the deadline stops retries
    c = Clock(); f, b = fails(99)
    try: retry(f, c, tries=99, deadline=3.0); assert False
    except Retryable: assert c.now() <= 3.0
def t04():                       # breaker opens, then probes
    c = Clock(); br = Breaker(c, fails=2, cool=10)
    for _ in range(2):
        try: br.call(fails(9)[0])
        except Retryable: pass
    try: br.call(lambda: "x"); assert False
    except Open: pass
    c.sleep(10); assert br.call(lambda: "x") == "x"
def t05():                       # bucket spaces out a burst
    c = Clock(); b = Bucket(c, rate=5, size=5)
    for _ in range(10): b.take()
    assert abs(c.now() - 1.0) < 1e-9

def setup(**kw):
    c, db = Clock(), connect()
    w = Worker("w", db, c, Flaky(ocr, **kw), Flaky(caption))
    docs = {}
    for d in DOCS:
        docs[(d["id"], d["rev"])] = d; enqueue(db, d)
    while w.run(docs): pass
    return c, db, w, docs
def add(db, docs, d):
    docs[(d["id"], d["rev"])] = d; enqueue(db, d)
def t06():                       # 429 storm absorbed by retries
    _, db, w, _ = setup(fail_on=(1, 2, 3))
    assert len(w.events) == 3
    assert db.execute("SELECT COUNT(*) FROM revisions WHERE "
                      "state='active'").fetchone()[0] == 2
def t07():                       # killed worker: no partial rev
    c, db, w, docs = setup(); add(db, docs, AH200_B)
    assert w.run(docs, crash_after=2) == "killed"
    assert db.execute("SELECT COUNT(*) FROM chunks WHERE "
                      "rev='B'").fetchone()[0] == 0
    c.sleep(61); w2 = Worker("w2", db, c, Flaky(ocr), Flaky(caption))
    assert w2.run(docs) == "published"
    assert w2.calls["ocr"] == 1 and w2.calls["cache"] == 2
def t08():                       # outage: dead letter, then replay
    c, db, w, docs = setup(); w.vlm.down = True; add(db, docs, AH250)
    res = []
    for _ in range(3):
        res.append(w.run(docs)); c.sleep(31)
    assert res[-1].startswith("dead letter")
    assert rag.answer(DbStore(db), QUESTIONS[8])["status"] == "refused"
    w.vlm.down = False
    db.execute("UPDATE jobs SET state='queued', tries=0 "
               "WHERE state='dead'")
    assert w.run(docs) == "published"
    assert rag.answer(DbStore(db), QUESTIONS[8])["answer"] == "20 Nm"
def t09():                       # orders in OCR text quarantined
    _, db, w, docs = setup(); add(db, docs, DEALER); w.run(docs)
    assert db.execute("SELECT COUNT(*) FROM quarantine"
                      ).fetchone()[0] == 1
    assert rag.answer(DbStore(db), QUESTIONS[0])["answer"] == "18 Nm"
def t10():                       # tenant rule holds after publish
    _, db, w, docs = setup(); add(db, docs, NORTHGATE); w.run(docs)
    s = DbStore(db)
    assert not any(c.doc == "NG-SITE" for c in s.live("aurora"))
    assert any(c.doc == "NG-SITE" for c in s.live("northgate"))
def t11():                       # 5.6 bug reproduced, then fixed
    a = debug_rev.Loose()
    for d in DOCS: a.ingest(d)
    debug_rev.load_in_place(a, AH200_B, crash_after=3)
    assert debug_rev.revs_live(a, "AH-200-SM") == {
        "A": [13, 14], "B": [10, 11, 12]}
    assert rag.answer(a, debug_rev.CAP)["answer"] == "5 uF"
    c = Store()
    for d in DOCS + [AH200_B]: c.ingest(d)
    assert rag.answer(c, debug_rev.CAP)["answer"] == "6 uF"
def t12():                       # 5.7 same answers, bigger prompts
    s = Store()
    for d in DOCS: s.ingest(d)
    rows = compare_designs.run(s, QUESTIONS)
    assert all(r[1] == r[3] for r in rows)
    assert sum(r[4] for r in rows) > 3 * sum(r[2] for r in rows)
def t13():                       # 5.7 long manual is cut off
    s = Store(); s.ingest(compare_designs.fat_manual())
    r = longctx.answer(s, QUESTIONS[0])
    assert r["status"] == "refused" and r["cut"] > 0
    assert rag.answer(s, QUESTIONS[0])["answer"] == "18 Nm"

TESTS = [("Guards", t01, "jitter within cap"),
         ("Guards", t02, "400 not retried"),
         ("Guards", t03, "deadline stops retries"),
         ("Guards", t04, "breaker opens and recovers"),
         ("Guards", t05, "bucket spaces a burst"),
         ("Prod", t06, "429 storm absorbed"),
         ("Prod", t07, "killed worker resumes, no partial"),
         ("Prod", t08, "outage: dead letter, replay"),
         ("Prod", t09, "injected orders quarantined"),
         ("Prod", t10, "tenant rule after publish"),
         ("Debug", t11, "mixed revision reproduced, fixed"),
         ("Alt", t12, "whole manual: same, 3x tokens"),
         ("Alt", t13, "long manual cut off")]

if __name__ == "__main__":
    ok = 0
    for i, (group, fn, name) in enumerate(TESTS, 1):
        try:
            fn(); res = "ok"; ok += 1
        except Exception as e:
            res = f"FAIL {type(e).__name__} {e}"
        print(f"{group:<9} {i:02d} {name:<36} {res}")
    print(f"{len(TESTS)} tests, {ok} passed")
