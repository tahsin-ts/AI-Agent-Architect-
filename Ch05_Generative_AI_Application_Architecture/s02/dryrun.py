# Dry runs for the Step 5 listings: one sample input each, traced step by step on the mock
# providers. Every value printed here is what the book's dry-run tables show.
import random, sqlite3
import adapters
from providers import Nimbus, Corvid, NimbusError
from adapters import nimbus_call, corvid_call, Retryable, Fatal
from resilience import Breaker, backoff
from gateway import Gateway, PRICE
from prod_gateway import ProdGateway
from debug_breaker import BuggyBreaker
from hedge import HedgedGateway
from traffic import MSGS

def q1():
    print("== Q1 adapters ==")
    print(f"messages: system {len(MSGS[0]['content'])} chars, user {len(MSGS[1]['content'])} chars")
    r = nimbus_call(Nimbus(outage=None), "nimbus-large", MSGS, 300, 60.0)
    print(f"nimbus ok    -> {r}")
    r = corvid_call(Corvid(), "corvid-pro", MSGS, 300, 60.0)
    print(f"corvid ok    -> {r}")
    for sdk, model, now, label in ((Nimbus(), "nimbus-large", 950.0, "503 outage"),
                                   (Nimbus(outage=None, retired={"nimbus-large": 0}), "nimbus-large", 5.0, "404 retired")):
        try:
            nimbus_call(sdk, model, MSGS, 300, now)
        except (Retryable, Fatal) as e:
            print(f"nimbus {label} -> {type(e).__name__}({e}) scope={getattr(e, 'scope', '-')}")

def q2():
    print("== Q2 call_with_retry during the outage, support chat, breaker already has 3 failures ==")
    b, rng, nim = Breaker(), random.Random(7), Nimbus()
    for t in (899.6, 899.8, 900.1):
        b.failure(t)
    t, start = 900.5, 900.5
    for attempt in range(2):
        print(f" attempt {attempt + 1} at t={t:.2f}: allow={b.allow(t)} state={b.state}")
        try:
            nimbus_call(nim, "nimbus-large", MSGS, 300, t)
        except Retryable as e:
            b.failure(t + e.elapsed)
            d = backoff(attempt, rng)
            print(f"   Retryable({e}); failures in window={len(b.fails)} state={b.state}; backoff {d:.3f} s")
            t += e.elapsed + d
    print(f" give up on nimbus at t={t:.2f}; breaker events {b.events}")
    print(f" next call at t=901.0: allow={b.allow(901.0)} (skipped, no call made)")
    print(f" at t=921.0: allow={b.allow(921.0)} state={b.state} (this caller is the probe)")

def q3():
    print("== Q3 gateway.call('support_chat', 't-014', ...) at t=901.0, Nimbus breaker open ==")
    gw = Gateway({"nimbus": Nimbus(), "corvid": Corvid()})
    for t in (899.6, 899.8, 900.1, 900.3, 900.4):
        gw.breakers["nimbus"].failure(t)
    left, _ = gw.quota.b.get("t-014", (30, 901.0))
    print(f" quota bucket t-014 before: {left} tokens")
    r = gw.call("support_chat", "t-014", MSGS, 300, 901.0)
    print(f" bucket after: {gw.quota.b['t-014'][0]}; nimbus state {gw.breakers['nimbus'].state} -> skipped")
    p = PRICE[r['model']]
    print(f" corvid-pro: {r['tokens_in']} in x ${p[0]}/1M + {r['tokens_out']} out x ${p[1]}/1M = ${r['cost_usd']}")
    print(f" log: {r}")

def q4():
    print("== Q4 per_feature on five rows ==")
    con = sqlite3.connect(":memory:")
    con.executescript(open("schema.sql").read())
    rows = [(1.0, "support_chat", "t-1", "ok", "nimbus", "nimbus-large", 1, 147, 200, 0.002368, 5.4),
            (2.0, "support_chat", "t-2", "ok", "corvid", "corvid-pro", 2, 147, 180, 0.002601, 6.1),
            (3.0, "support_chat", "t-3", "error", None, None, 2, 0, 0, 0.0, 8.0),
            (4.0, "review_summary", "t-1", "queued", None, None, 2, 0, 0, 0.0, 0.3),
            (5.0, "review_summary", "t-2", "ok", "nimbus", "nimbus-mini", 1, 147, 120, 0.000094, 1.8)]
    con.executemany("INSERT INTO gateway_calls (ts, feature, tenant, outcome, provider, model, tries, tokens_in, "
                    "tokens_out, cost_usd, latency_s) VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    import store
    sql = dict(store.queries())["per_feature"]
    for row in con.execute(sql):
        print(" ", row)

def q5():
    print("== Q5 production: replay, reserve, retired model ==")
    g = ProdGateway({"nimbus": Nimbus(outage=None), "corvid": Corvid()})
    a = g.call("support_chat", "t-1", MSGS, 300, 100.0, key="t-1:42")
    b = g.call("support_chat", "t-1", MSGS, 300, 105.0, key="t-1:42")
    print(f" first  t=100.0 key t-1:42 -> {a['outcome']} ${a['cost_usd']} latency {a['latency_s']} s")
    print(f" resend t=105.0 key t-1:42 -> {b['outcome']} ${b['cost_usd']} waits {b['latency_s']} s (answer already there)")
    g = ProdGateway({"nimbus": Nimbus(outage=(0, 999)), "corvid": Corvid()})
    for i in range(5):
        g.breakers["nimbus"].failure(i * 0.1)
    g.used[("corvid", 16)] = 421
    print(f" corvid used this minute 421 of 600; reserve line {0.7 * 600:.0f}")
    for f in ("email_triage", "support_chat"):
        r = g.call(f, "t-2", MSGS, 300, 960.0)
        print(f"   {f:13} -> {r['outcome']} via {r['provider']}")
    g = ProdGateway({"nimbus": Nimbus(outage=None, retired={"nimbus-mini": 0}), "corvid": Corvid()})
    for t in (10.0, 11.0):
        r = g.call("email_triage", "t-3", MSGS, 300, t)
        print(f" t={t} email_triage -> {r['outcome']} via {r['provider']} tries {r['tries']}; alerts {g.alerts}")

def debug():
    print("== 5.6 buggy vs fixed allow() after the breaker opened at t=900 ==")
    for cls in (BuggyBreaker, Breaker):
        b = cls()
        for i in range(5):
            b.failure(900 + i * 0.01)
        out = [(t, b.allow(t), b.state) for t in (910.0, 920.1, 921.0)]
        print(f" {cls.__name__:12}", out)

def hedge():
    print("== 5.7 hedged support chat call during the hung spell ==")
    g = HedgedGateway({"nimbus": Nimbus(outage=None, slow=(0, 999)), "corvid": Corvid()})
    r = g.call("support_chat", "t-5", MSGS, 300, 100.0)
    print(f" nimbus answer would arrive {Nimbus(outage=None, slow=(0, 999)).chat('nimbus-large', MSGS, 300, 100.0)['latency_s']:.2f} s "
          f"after the start; hedge to corvid at 5.9 s")
    print(f" -> {r['outcome']} via {r['provider']} after {r['latency_s']:.2f} s, billed ${r['cost_usd']:.6f} (both calls)")

if __name__ == "__main__":
    for f in (q1, q2, q3, q4, q5, debug, hedge):
        f(); print()
