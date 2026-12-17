# Tests for Steps 5.1 to 5.4. python3 test_v2.py
import sqlite3
from corpus import DOCS, AH200_B, NORTHGATE
from ingest import Store
from questions import QUESTIONS
import rag, workflow, store as sq, eval as ev

def fresh(*extra):
    s = Store()
    for d in DOCS + list(extra):
        s.ingest(d)
    return s

Q = {q["id"]: q for q in QUESTIONS}
def t01():                     # every table row is its own chunk
    s = fresh()
    rows = [c for c in s.live() if c.modality == "table"]
    assert len(rows) == 16 and all("rev A" in c.text for c in rows)
def t02():                     # scanned page read by OCR, kept
    c = [c for c in fresh().live() if c.source == "ocr"]
    assert len(c) == 4 and all(x.page in (14, 24) for x in c)
def t03():                     # new revision replaces old in one go
    s = fresh(); r = s.ingest(AH200_B)
    assert r["replaced"] == "A"
    assert {c.rev for c in s.live() if c.doc == "AH-200-SM"} == {"B"}
def t04():                     # bad document refused before writes
    s = fresh(); n = len(s.chunks)
    try:
        s.ingest({"id": "X", "pages": []}); assert False
    except ValueError:
        assert len(s.chunks) == n
def t05():                     # private notes stay with the tenant
    s = fresh(NORTHGATE)
    assert not any(c.doc == "NG-SITE" for c in s.live("aurora"))
    assert any(c.doc == "NG-SITE" for c in s.live("northgate"))
def t06():                     # the gold set
    _, score, _, _ = ev.run()
    assert score["base"][:2] == [2, 4] and score["v2"][:2] == [10, 0]
def t07():                     # unit filter beats the AH-300 page
    r = rag.answer(fresh(), Q["Q1"])
    assert r["answer"] == "18 Nm" and r["cite"].startswith("AH-200")
def t08():                     # photo and words disagree: ask
    r = rag.answer(fresh(), dict(Q["Q2"], text="charge on the AH-300"))
    assert r["status"] == "ask"
def t09():                     # a guess is never shown
    r = rag.answer(fresh(), Q["Q11"])
    assert r["status"] == "refused" and "p13" in r["why"]
def t10():                     # voice note: spoken model number
    assert rag.answer(fresh(), Q["Q10"])["answer"] == "7.5 uF"
def t11():                     # three parts, one unit, all cited
    r = workflow.run(fresh(), photo="photo_0412.jpg",
                     voice="voice_1130.wav")
    assert r["status"] == "answered" and len(r["parts"]) == 3
    assert all(p["cite"] for p in r["parts"])
def t12():                     # one part missing: partial, said so
    r = workflow.run(fresh(), text="AH-200 factory charge and E99")
    assert r["status"] == "partial"
    assert "not in the manual" in workflow.reply(r)
def t13():                     # planner output is checked
    assert workflow.check_plan("not json")[0] is None
    assert workflow.check_plan('[{"kind": "delete"}]')[0] is None
    assert workflow.check_plan('[' + ','.join(['{"kind":"charge"}']
                                              * 6) + ']')[0] is None
def t14():                     # one active revision per document
    db = sq.connect()
    for d in DOCS: sq.publish(db, d)
    sq.publish(db, AH200_B)
    try:
        db.execute("UPDATE revisions SET state='active' "
                   "WHERE doc='AH-200-SM' AND rev='A'"); assert False
    except sqlite3.IntegrityError:
        pass
def t15():                     # foreign keys are on
    db = sq.connect()
    try:
        db.execute("INSERT INTO chunks VALUES ('x','NOPE','A','p1',"
                   "1,'text','pdf','t')"); assert False
    except sqlite3.IntegrityError:
        pass
def t16():                     # tenant query hides private notes
    db = sq.connect()
    for d in DOCS + [NORTHGATE]: sq.publish(db, d)
    q = sq.queries()["chunks_for"]
    a = db.execute(q, {"unit": "AH-200", "tenant": "aurora"}).fetchall()
    n = db.execute(q, {"unit": "AH-200", "tenant": "northgate"}
                   ).fetchall()
    assert len(n) == len(a) + 1
def t17():                     # retired-revision answers are found
    out = __import__("subprocess").run(
        ["python3", "store.py"], capture_output=True, text=True).stdout
    part = out.split("-- answers_now_wrong")[1].split("--")[0]
    assert "5 uF" in part and part.count("AH-200 |") == 1

TESTS = [("Q1Ingest", t01, "table rows are chunks"),
         ("Q1Ingest", t02, "scanned pages through OCR"),
         ("Q1Ingest", t03, "new revision swaps in whole"),
         ("Q1Ingest", t04, "bad document writes nothing"),
         ("Q1Ingest", t05, "private notes stay private"),
         ("Q2Answer", t06, "gold set 2/11 -> 10/11"),
         ("Q2Answer", t07, "unit filter picks AH-200"),
         ("Q2Answer", t08, "photo and words disagree"),
         ("Q2Answer", t09, "guess refused, figure named"),
         ("Q2Answer", t10, "voice note answered"),
         ("Q3Flow", t11, "three parts, all cited"),
         ("Q3Flow", t12, "partial answer said plainly"),
         ("Q3Flow", t13, "planner output checked"),
         ("Q4SQL", t14, "one active revision"),
         ("Q4SQL", t15, "foreign keys enforced"),
         ("Q4SQL", t16, "tenant filter in SQL"),
         ("Q4SQL", t17, "answers now wrong found")]

if __name__ == "__main__":
    ok = 0
    for i, (group, fn, name) in enumerate(TESTS, 1):
        try:
            fn(); res = "ok"; ok += 1
        except Exception as e:
            res = f"FAIL {type(e).__name__} {e}"
        print(f"{group:<9} {i:02d} {name:<36} {res}")
    print(f"{len(TESTS)} tests, {ok} passed")
