# Tests for Q1-Q4 on the mock providers. Run: python3 test_v2.py
import random, sqlite3
from providers import Nimbus, Corvid
from adapters import nimbus_call, corvid_call, Retryable, Fatal, Reply
from resilience import Breaker, backoff, call_with_retry
from gateway import Gateway, Quota
from traffic import MSGS
import store

def raises(fn, exc):
    try:
        fn()
    except exc as e:
        return e
    raise AssertionError(f"expected {exc.__name__}")

def t_adapters_same_reply():
    a = nimbus_call(Nimbus(outage=None), "nimbus-mini", MSGS, 300, 0)
    b = corvid_call(Corvid(), "corvid-flash", MSGS, 300, 0)
    assert isinstance(a, Reply) and isinstance(b, Reply) and a.tokens_in > 0 and b.tokens_out > 0

def t_outage_is_retryable():
    raises(lambda: nimbus_call(Nimbus(), "nimbus-mini", MSGS, 300, 1000), Retryable)

def t_corvid_unavailable_retryable():
    raises(lambda: corvid_call(Corvid(outage=(0, 10)), "corvid-flash", MSGS, 300, 5), Retryable)

def t_too_long_is_model_fatal():
    big = [{"role": "user", "content": "z" * 40_000}]
    e = raises(lambda: nimbus_call(Nimbus(outage=None), "nimbus-mini", big, 300, 0), Fatal)
    assert e.scope == "model"

def t_retired_is_model_fatal():
    e = raises(lambda: corvid_call(Corvid(retired={"corvid-pro": 0}), "corvid-pro", MSGS, 300, 1), Fatal)
    assert e.scope == "model"

def t_empty_prompt_is_request_fatal():
    e = raises(lambda: corvid_call(Corvid(), "corvid-flash", [{"role": "system", "content": "s"}], 300, 0), Fatal)
    assert e.scope == "request"

def t_timeout_carries_elapsed():
    e = raises(lambda: nimbus_call(Nimbus(outage=None, slow=(0, 99)), "nimbus-large", MSGS, 300, 1, 4.0), Retryable)
    assert e.elapsed == 4.0

def t_backoff_bounds():
    rng = random.Random(1)
    for a in range(6):
        d = min(2.0, 0.2 * 2 ** a)
        assert all(d / 2 <= backoff(a, rng) <= d for _ in range(50))

def t_breaker_opens_after_five():
    b = Breaker()
    for i in range(5):
        b.failure(i)
    assert b.state == "open" and not b.allow(10)

def t_breaker_old_failures_expire():
    b = Breaker()
    for t in (0, 10, 40, 50, 60):
        b.failure(t)
    assert b.state == "closed"

def t_breaker_one_probe_then_closes():
    b = Breaker()
    for i in range(5):
        b.failure(i)
    assert b.allow(25) and b.state == "half_open" and not b.allow(25.1)
    b.success(26)
    assert b.state == "closed"

def t_breaker_probe_failure_reopens():
    b = Breaker()
    for i in range(5):
        b.failure(i)
    b.allow(25); b.failure(26)
    assert b.state == "open" and b.opened == 26

def t_retry_stops_at_deadline():
    def fn(t):
        raise Retryable("x", elapsed=3.0)
    r, t, n = call_with_retry(fn, Breaker(), 0.0, 2.0, random.Random(1), tries=5)
    assert r is None and n == 1

def t_quota_burst_then_rate():
    q = Quota(rpm=60, burst=3)
    assert [q.take("a", 0) for _ in range(4)] == [True, True, True, False]
    assert q.take("a", 1.0) and q.take("b", 0)

def t_gateway_fallback_in_outage():
    gw = Gateway({"nimbus": Nimbus(), "corvid": Corvid()})
    r = gw.call("support_chat", "t-001", MSGS, 300, 1000)
    assert r["outcome"] == "ok" and r["provider"] == "corvid"

def t_gateway_queues_batch():
    gw = Gateway({"nimbus": Nimbus(), "corvid": Corvid()})
    r = gw.call("review_summary", "t-001", MSGS, 300, 1000)
    assert r["outcome"] == "queued" and len(gw.queue) == 1

def t_gateway_quota():
    gw = Gateway({"nimbus": Nimbus(outage=None), "corvid": Corvid()})
    out = [gw.call("email_triage", "t-9", MSGS, 300, 0.01 * i)["outcome"] for i in range(40)]
    assert out.count("ok") == 30 and out.count("quota") == 10

def t_gateway_cost():
    gw = Gateway({"nimbus": Nimbus(outage=None), "corvid": Corvid()})
    r = gw.call("email_triage", "t-1", MSGS, 300, 0)
    assert abs(r["cost_usd"] - (r["tokens_in"] * 0.15 + r["tokens_out"] * 0.6) / 1e6) < 1e-6

def t_sql_loads_and_counts():
    con, n = store.load()
    assert con.execute("SELECT COUNT(*) FROM gateway_calls").fetchone()[0] == n > 30_000

def t_sql_queries_run():
    con, _ = store.load()
    res = {name: con.execute(sql).fetchall() for name, sql in store.queries()}
    assert len(res["per_feature"]) == 4 and res["top_tenants"][0][0] == "t-099"
    assert any(row[3] == 100.0 for row in res["fallback_by_5min"])

def t_sql_rejects_bad_outcome():
    con, _ = store.load()
    raises(lambda: con.execute("INSERT INTO gateway_calls (ts, feature, tenant, outcome, tries, latency_s) "
                               "VALUES (0, 'x', 'y', 'maybe', 0, 0)"), sqlite3.IntegrityError)

if __name__ == "__main__":
    tests = [(k, v) for k, v in dict(globals()).items() if k.startswith("t_")]
    passed = 0
    for name, fn in tests:
        try:
            fn(); passed += 1; print(f"ok   {name[2:]}")
        except Exception as e:
            print(f"FAIL {name[2:]}: {e!r}")
    print(f"{passed}/{len(tests)} passed")
