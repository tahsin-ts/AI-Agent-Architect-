# Tests for Q5 and the Step 5.6 fix: retries, breaker, budget, job queue, desk, periods.
# Run: python3 test_production.py
import json, os, random
import jobs
from desk import process, write_sentence, REMOVED
from mock_llm import MockLLM, SimClock
from nightlib import guards
from periods import parse_period
from resilience import Breaker, RetryBudget, call, Transient, Fatal, BreakerOpen
from sim import make_filing
from structured import draft

FACTS = make_filing(random.Random(7))

def db_fresh(name="out/test_prod.db"):
    if os.path.exists(name): os.remove(name)
    return jobs.open_db(name)

def flaky(errors):
    it = iter(errors)
    def fn(timeout):
        e = next(it, None)
        if e: raise e
        return "ok"
    return fn

def t_retry_then_ok():
    c = SimClock(); g = guards(c, random.Random(1))
    return call(flaky([Transient("503"), Transient("429")]), **g) == "ok"

def t_fatal_not_retried():
    c = SimClock(); g = guards(c, random.Random(1)); n = []
    def fn(timeout): n.append(1); raise Fatal("401")
    try: call(fn, **g)
    except Fatal: return len(n) == 1

def t_deadline():
    c = SimClock(); g = guards(c, random.Random(1)); g["deadline"] = 15
    def fn(timeout): c.advance(timeout); raise Transient("timeout")
    try: call(fn, **g)
    except Transient as e: return "deadline" in str(e) and c() < 20

def t_breaker_opens_and_half_opens():
    c = SimClock(); b = Breaker(3, 30, c)
    for _ in range(3): b.record(False)
    shut = not b.allow(); c.advance(31)
    return shut and b.allow()

def t_budget():
    b = RetryBudget(0.10, 2); b.firsts = 10
    return [b.take() for _ in range(4)] == [True, True, True, False]

def t_claim_once():
    db = db_fresh(); jobs.enqueue(db, "A", 1)
    return jobs.claim(db, "w1", 0) is not None and jobs.claim(db, "w2", 1) is None

def t_lease_expiry_and_fencing():
    db = db_fresh(); jobs.enqueue(db, "A", 1)
    j1 = jobs.claim(db, "w1", 0, lease_s=120); j2 = jobs.claim(db, "w2", 121)
    try: jobs.save_sentence(db, j1, "w1", 1, "x")
    except RuntimeError: return j2 is not None
    return False

def t_publish_once():
    db = db_fresh(); jobs.enqueue(db, "A", 1); j = jobs.claim(db, "w1", 0)
    first = jobs.publish(db, j, "w1", "body", 1)
    db.execute("UPDATE jobs SET state='queued', lease_until=NULL"); j = jobs.claim(db, "w1", 2)
    return first and not jobs.publish(db, j, "w1", "body", 3)

def t_transient_requeues_with_refund():
    db = db_fresh(); jobs.enqueue(db, "A", 1); j = jobs.claim(db, "w1", 0)
    st = jobs.fail(db, j, "503", now=0, delay=60)
    row = db.execute("SELECT state, tries FROM jobs").fetchone()
    return st == "requeued" and row == ("queued", 0) and jobs.claim(db, "w1", 30) is None

def t_new_version_is_new_job():
    db = db_fresh(); jobs.enqueue(db, "A", 1); jobs.enqueue(db, "A", 1); jobs.enqueue(db, "A", 2)
    return db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 2

def t_sentence_retry_fixes_wrong_period():
    c = SimClock(); llm = MockLLM(seed=1, clock=c)
    bad = json.dumps({"text": "Third-quarter revenue was {v}.", "tool": "get_fact", "metric": "revenue", "period": "YTD_26"})
    real = llm.pick; seq = [bad]
    llm.pick = lambda n, timeout: seq.pop() if seq else real(n, timeout)
    text, why = write_sentence(llm, 1, FACTS, guards(c, random.Random(1)))
    return "[F1]" in text and why and "period" in why[0]

def t_free_number_removed():
    c = SimClock(); llm = MockLLM(seed=1, clock=c)
    llm.pick = lambda n, timeout: json.dumps({"text": "Revenue was about $41 million.", "tool": "none"})
    return write_sentence(llm, 1, FACTS, guards(c, random.Random(1)))[0] == REMOVED

def t_write_tool_refused():
    c = SimClock(); llm = MockLLM(seed=1, clock=c)
    llm.pick = lambda n, timeout: json.dumps({"text": "x {v}", "tool": "publish_note"})
    text, why = write_sentence(llm, 1, FACTS, guards(c, random.Random(1)))
    return text == REMOVED and "not allowed" in why[0]

def t_process_blocks_rating():
    db = db_fresh(); c = SimClock(); llm = MockLLM(seed=2, clock=c)
    llm.closing = lambda timeout: "We rate the stock a Buy."
    jobs.enqueue(db, "A", 1); j = jobs.claim(db, "w1", 0)
    st = process(db, j, "w1", llm, FACTS, guards(c, random.Random(1)), c)
    body = db.execute("SELECT body FROM published").fetchone()[0]
    return st == "published" and "rate" not in body

def t_periods():
    cases = {"Revenue for 3Q26 was": "Q3_26", "for Q3 2026": "Q3_26", "nine months ended": "YTD_26",
             "three months ended September 30": "Q3_26", "Revenue grew.": None}
    return all(parse_period(k) == v for k, v in cases.items())

def t_structured_draft():
    c = SimClock(); llm = MockLLM(seed=3, clock=c)
    body, log = draft(llm, FACTS, guards(c, random.Random(1)))
    return body.count("[") == 7 and REMOVED not in body

TESTS = [("retries a 503 and a 429, then ok", t_retry_then_ok),
         ("never retries a 401", t_fatal_not_retried),
         ("stops at the deadline", t_deadline),
         ("breaker opens, half-opens after cooldown", t_breaker_opens_and_half_opens),
         ("retry budget: 10% of firsts plus floor", t_budget),
         ("a job is claimed once", t_claim_once),
         ("expired lease: new owner, old one fenced", t_lease_expiry_and_fencing),
         ("publish once per filing and version", t_publish_once),
         ("provider error requeues, try refunded", t_transient_requeues_with_refund),
         ("restatement (version 2) is a new job", t_new_version_is_new_job),
         ("wrong period caught, retry fixes it", t_sentence_retry_fixes_wrong_period),
         ("model's own number: sentence removed", t_free_number_removed),
         ("a write tool is refused", t_write_tool_refused),
         ("rating sentence never published", t_process_blocks_rating),
         ("period parser reads 5 forms", t_periods),
         ("structured draft: 7 checked sentences", t_structured_draft)]
passed = 0
for i, (name, fn) in enumerate(TESTS, 1):
    try: ok = bool(fn())
    except Exception as e: ok = False; print("   ", type(e).__name__, e)
    passed += ok
    print(f"Production {i:02d} {name:44s} {'ok' if ok else 'FAIL'}")
print(f"{passed}/{len(TESTS)} passed")
