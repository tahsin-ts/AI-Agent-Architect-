# 12 checks for the production path: scope, retries, breaker, rate limit, cache, delivery, audit.
# Run: python3 test_production.py
import random, sqlite3
from guard import Blocked
from guards import retry, Breaker, Bucket, Transient, BreakerOpen, RateLimited
from mock_api import ModelAPI, FlakyRun, FakeClock
from prod_agent import Desk
from scope import connect_as, run_scoped
from deliver import deliver
from chat_service import ChatService
from questions import EVAL

Q1, Q5 = EVAL["Q1"][0], EVAL["Q5"][0]
FIN, NADIA, SAM = ({"id": "u-fin", "region": None}, {"id": "u-nadia", "region": "North"},
                   {"id": "u-sam", "region": "South"})
quiet = lambda *a: None
def desk(api=None, **kw):
    return Desk(api or ModelAPI(), clock=kw.pop("clock", FakeClock()), rng=random.Random(7),
                log=quiet, **kw)
def raises(fn, exc):
    try: fn(); return False
    except exc: return True

def scope_rows():
    db, _, _ = connect_as(NADIA)
    return run_scoped(db, "SELECT DISTINCT region FROM customers")[1] == [("North",)]
def scope_no_email():
    db, _, _ = connect_as(NADIA)
    return raises(lambda: run_scoped(db, "SELECT email FROM customers"), Blocked)
def scope_no_main():
    db, _, _ = connect_as(NADIA)
    return raises(lambda: run_scoped(db, "SELECT COUNT(*) FROM main.orders"), Blocked)
def retry_recovers():
    calls, c = [], FakeClock()
    def fn():
        calls.append(1)
        if len(calls) < 3: raise Transient("503")
        return "ok"
    return retry(fn, clock=c, rng=random.Random(1)) == "ok" and len(calls) == 3 and c.t < 1.0
def retry_deadline():
    c = FakeClock()
    def fn(): c.t += 3; raise Transient("timeout")
    return raises(lambda: retry(fn, clock=c, deadline=5.0), Transient) and c.t < 10
def breaker_cycle():
    c = FakeClock(); b = Breaker("wh", limit=3, cooldown=30, clock=c)
    def bad(): raise Transient("503")
    for _ in range(3): raises(lambda: b.call(bad), Transient)
    fast = raises(lambda: b.call(lambda: 1), BreakerOpen)
    c.t += 31
    return fast and b.call(lambda: 1) == 1 and b.state == "closed"
def bucket_limits():
    c = FakeClock(); b = Bucket(0.5, 10, clock=c)
    for _ in range(10): b.take()
    refused = raises(b.take, RateLimited)
    c.t += 2
    return refused and b.take() is None
def cache_key_scoped():
    d = desk()
    return len({d.key(u, Q1, "v1") for u in (FIN, NADIA, SAM)} | {d.key(NADIA, Q1, "v2")}) == 4
def cache_hit_same_scope():
    d = desk(); d.ask(NADIA, Q1); r = d.ask(NADIA, Q1)
    return r["cache_hit"] and d.ask(SAM, Q1)["rows"] == [("South", 78862.55, 2448)]
def brownout_error():
    d = desk(run=FlakyRun(run_scoped, fail_first=99))
    r = d.ask(FIN, Q1)
    return r["status"] == "error" and r["badge"] is None and r["rows"] is None
def delivery_once():
    chat, ob = ChatService(), sqlite3.connect(":memory:")
    res = desk().ask(FIN, Q1)
    raises(lambda: deliver("rev", "W41", res, chat, ob, crash="after_post"), SystemExit)
    deliver("rev", "W41", res, chat, ob); deliver("rev", "W41", res, chat, ob)
    return len(chat.posts) == 1
def audit_rows():
    d = desk(); d.ask(FIN, Q1); d.ask(NADIA, Q5); d.ask(FIN, Q1)
    got = d.audit.execute("SELECT status, badge, attempts, cache_hit FROM questions").fetchall()
    bad = d.audit.execute("SELECT COUNT(*) FROM questions WHERE status <> 'answered' "
                          "AND badge IS NOT NULL").fetchone()[0]
    return got == [("answered", "reconciled", 2, 0), ("answered", "checked", 2, 0),
                   ("answered", "reconciled", 0, 1)] and bad == 0

TESTS = {"scope shows own region only": scope_rows, "scope hides email": scope_no_email,
         "scope blocks main.* reads": scope_no_main, "retry recovers from 503s": retry_recovers,
         "retry stops at the deadline": retry_deadline, "breaker opens and recovers": breaker_cycle,
         "bucket refuses a burst": bucket_limits, "cache key includes scope and version": cache_key_scoped,
         "cache never crosses scope": cache_hit_same_scope, "brownout gives error, no number": brownout_error,
         "report posted once after a crash": delivery_once, "audit rows match what happened": audit_rows}
if __name__ == "__main__":
    passed = 0
    for name, fn in TESTS.items():
        try: ok = bool(fn())
        except Exception as e: ok = False; print("   ", type(e).__name__, e)
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"{passed}/{len(TESTS)} passed")
