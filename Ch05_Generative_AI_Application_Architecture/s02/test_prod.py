# Tests for the Q5 production gateway and the Step 5.6 fix. Run: python3 test_prod.py
from providers import Nimbus, Corvid
from prod_gateway import ProdGateway, TokenQuota
from gateway import Gateway
from resilience import Breaker
from debug_breaker import BuggyBreaker
from traffic import MSGS
import incidents

def gw(**nim):
    return ProdGateway({"nimbus": Nimbus(**({"outage": None} | nim)), "corvid": Corvid()})

def t_timeout_keeps_deadline():
    r = gw(slow=(0, 999)).call("support_chat", "t-1", MSGS, 300, 10)
    assert r["outcome"] == "error" and r["latency_s"] <= 8.5

def t_hung_provider_opens_breaker():
    g = gw(slow=(0, 999))
    for i in range(8):
        g.call("support_chat", "t-1", MSGS, 300, 10 + i)
    assert g.breakers["nimbus"].state == "open"
    assert g.call("support_chat", "t-1", MSGS, 300, 20)["provider"] == "corvid"

def t_idempotent_replay_not_billed():
    g = gw()
    a = g.call("support_chat", "t-1", MSGS, 300, 0, key="q-1")
    b = g.call("support_chat", "t-1", MSGS, 300, 5, key="q-1")
    assert a["outcome"] == "ok" and b["outcome"] == "replayed" and b["cost_usd"] == 0

def t_bad_request_logged_not_raised():
    g = gw(retired={"nimbus-large": 0})       # Nimbus gone, Corvid refuses the request
    r = g.call("support_chat", "t-1", [{"role": "system", "content": "s"}], 300, 0)
    assert r["outcome"] == "error" and r["tries"] == 2 and r["provider"] is None

def t_replay_expires():
    g = gw()
    g.call("support_chat", "t-1", MSGS, 300, 0, key="q-1")
    assert g.call("support_chat", "t-1", MSGS, 300, 700, key="q-1")["outcome"] == "ok"

def t_reserve_blocks_low_priority_fallback():
    g = gw(outage=(0, 999))
    g.used[("corvid", 0)] = 430                  # above 70% of 600
    assert g.call("email_triage", "t-1", MSGS, 300, 1)["outcome"] == "error"
    assert g.call("support_chat", "t-2", MSGS, 300, 1)["provider"] == "corvid"

def t_retired_model_moves_on_and_alerts_once():
    g = gw(retired={"nimbus-mini": 0})
    out = [g.call("email_triage", f"t-{i}", MSGS, 300, i)["provider"] for i in range(5)]
    assert out == ["corvid"] * 5 and len(g.alerts) == 1

def t_token_quota_counts_tokens():
    q = TokenQuota(tpm=60_000, burst=20_000)
    assert q.take("a", 15_000, 0) and not q.take("a", 10_000, 0) and q.take("a", 10_000, 6)

def t_heavy_tenant_capped():
    big = [{"role": "user", "content": "x" * 24_000}]
    g = gw()
    out = [g.call("email_triage", "t-031", big, 300, i)["outcome"] for i in range(20)]
    assert out.count("quota") > 0 and g.call("email_triage", "t-002", MSGS, 300, 20)["outcome"] == "ok"

def t_buggy_breaker_never_probes():
    b = BuggyBreaker()
    for i in range(5):
        b.failure(i)
    assert not b.allow(25) and not b.allow(100) and b.state == "half_open"

def t_fixed_breaker_probes():
    b = Breaker()
    for i in range(5):
        b.failure(i)
    assert b.allow(25)

def t_incidents_fixed():
    ev = incidents.load({"support_chat": 200}, 10, start=600)
    q5 = incidents.run(ProdGateway, {"nimbus": Nimbus(outage=None, slow=(780, 1080)), "corvid": Corvid()}, ev)
    q3 = incidents.run(Gateway, {"nimbus": Nimbus(outage=None, slow=(780, 1080)), "corvid": Corvid()}, ev)
    late = lambda g: sum(r["latency_s"] > 8 for r in g.log)
    assert late(q5) < 20 < 900 < late(q3)

if __name__ == "__main__":
    tests = [(k, v) for k, v in dict(globals()).items() if k.startswith("t_")]
    passed = 0
    for name, fn in tests:
        try:
            fn(); passed += 1; print(f"ok   {name[2:]}")
        except Exception as e:
            print(f"FAIL {name[2:]}: {e!r}")
    print(f"{passed}/{len(tests)} passed")
