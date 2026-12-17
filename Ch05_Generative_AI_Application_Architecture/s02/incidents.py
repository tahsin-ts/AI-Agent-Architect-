# Step 5.5: five incidents from Kestrel's first months with the gateway. Each one runs the same
# seeded traffic through the Q3 gateway and the Q5 production gateway on mock providers.
import random
from providers import Nimbus, Corvid
from gateway import Gateway, ROUTES
from prod_gateway import ProdGateway
from traffic import MSGS

def load(rpm, minutes, start=0, seed=5, tenants=40):
    rng, ev = random.Random(seed), []
    for m in range(minutes):
        for f, n in rpm.items():
            ev += [(start + (m + rng.random()) * 60, f, f"t-{rng.randint(1, tenants):03d}")
                   for _ in range(n)]
    return sorted(ev)

BASE = {"support_chat": 200, "trip_planner": 80, "email_triage": 150, "review_summary": 70}

def run(gw_cls, sdks, events, msgs=lambda e: MSGS, key=None):
    gw = gw_cls(sdks)
    for e in events:
        t, f, ten = e
        if gw_cls is ProdGateway:
            gw.call(f, ten, msgs(e), 300, t, key=key(e) if key else None)
        else:
            gw.call(f, ten, msgs(e), 300, t)
    return gw

def summary(gw, features):
    out = []
    for f in features:
        rs = [r for r in gw.log if r["feature"] == f and r["outcome"] != "replayed"]
        dl = ROUTES[f]["deadline"]
        on_time = sum(r["outcome"] == "ok" and r["latency_s"] <= dl for r in rs)
        out.append(f"{f} {on_time / len(rs):.1%} on time")
    return ", ".join(out)

def i1_hung():
    print("1. Hung provider: Nimbus answers 30 s late for 5 minutes (no errors)")
    ev = load({"support_chat": 200}, 10, start=600)
    for cls in (Gateway, ProdGateway):
        gw = run(cls, {"nimbus": Nimbus(outage=None, slow=(780, 1080)), "corvid": Corvid()}, ev)
        slow = [r for r in gw.log if 780 <= r["t"] < 1080]
        late = sum(r["latency_s"] > 8 for r in slow)
        err = sum(r["outcome"] != "ok" for r in slow)
        print(f"   {cls.__name__:12} during the slow spell: {len(slow)} requests, "
              f"{late} answered after the 8 s deadline, {err} errors, "
              f"breaker opened at {[t for t, s in gw.breakers['nimbus'].events if s == 'open'][:1]}")

def i2_double():
    print("2. Client retry: the support app re-sends any request with no answer after 5 s")
    ev0 = load({"support_chat": 200}, 10)
    nim = Nimbus(outage=None)
    lat = {e: nim.chat("nimbus-large", MSGS, 300, e[0])["latency_s"] for e in ev0}
    ev = sorted(ev0 + [(e[0] + 5.0, e[1], e[2], "retry", e[0]) for e in ev0 if lat[e] > 5.0])
    key = lambda e: f"{e[2]}:{e[4] if len(e) > 3 else e[0]:.3f}"
    for cls in (Gateway, ProdGateway):
        gw = cls({"nimbus": Nimbus(outage=None), "corvid": Corvid()})
        for e in ev:
            if cls is ProdGateway:
                gw.call(e[1], e[2], MSGS, 300, e[0], key=key(e))
            else:
                gw.call(e[1], e[2], MSGS, 300, e[0])
        billed = [r for r in gw.log if r["outcome"] == "ok"]
        print(f"   {cls.__name__:12} {len(ev0):,} questions, {len(ev) - len(ev0):,} re-sends, "
              f"{len(billed):,} billed calls, ${sum(r['cost_usd'] for r in billed):.2f}, "
              f"{sum(r['outcome'] == 'replayed' for r in gw.log):,} replayed")

def i3_fallback():
    print("3. Fallback overload: Nimbus down at Friday peak (1.5x traffic), all of it lands on Corvid")
    peak = {f: int(n * 1.5) for f, n in BASE.items()}
    ev = load(peak, 10, start=900)
    for cls in (Gateway, ProdGateway):
        gw = run(cls, {"nimbus": Nimbus(outage=(900, 1500)), "corvid": Corvid()}, ev)
        print(f"   {cls.__name__:12} " + summary(gw, ["support_chat", "trip_planner", "email_triage"]))

def i4_retired():
    print("4. Retired model: Nimbus retires nimbus-mini at minute 5 (404 model_not_found)")
    ev = load(BASE, 10)
    for cls in (Gateway, ProdGateway):
        gw = run(cls, {"nimbus": Nimbus(outage=None, retired={"nimbus-mini": 300}), "corvid": Corvid()}, ev)
        after = [r for r in gw.log if r["t"] >= 300 and r["feature"] == "email_triage"]
        ok = sum(r["outcome"] == "ok" for r in after)
        rv = [r["outcome"] for r in gw.log if r["feature"] == "review_summary" and r["t"] >= 300]
        alerts = getattr(gw, "alerts", [])
        print(f"   {cls.__name__:12} email triage after minute 5: {ok / len(after):.1%} ok; "
              f"review summaries after minute 5: {rv.count('error')} errors, {rv.count('queued')} queued; "
              f"alerts: {alerts if alerts else 'none'}")

def i5_tokens():
    print("5. Token-heavy tenant: t-031 sends 6,000-token email threads, 40 a minute")
    heavy = [{"role": "system", "content": "Triage this thread."},
             {"role": "user", "content": "x" * 24_000}]
    ev = load(BASE, 10) + [(m * 60 + random.Random(m * 7 + i).random() * 60, "email_triage", "t-031")
                           for m in range(10) for i in range(40)]
    ev.sort()
    msgs = lambda e: heavy if e[2] == "t-031" and e[1] == "email_triage" else MSGS
    for cls in (Gateway, ProdGateway):
        gw = run(cls, {"nimbus": Nimbus(outage=None), "corvid": Corvid()}, ev, msgs)
        others = [r for r in gw.log if r["tenant"] != "t-031"]
        mine = [r for r in gw.log if r["tenant"] == "t-031" and r["feature"] == "email_triage"]
        fb = sum(r["provider"] == "corvid" for r in others if r["outcome"] == "ok")
        print(f"   {cls.__name__:12} other tenants ok {sum(r['outcome'] == 'ok' for r in others) / len(others):.1%} "
              f"({fb:,} pushed to Corvid); t-031 heavy calls served {sum(r['outcome'] == 'ok' for r in mine)} "
              f"of {len(mine)}")

if __name__ == "__main__":
    for f in (i1_hung, i2_double, i3_fallback, i4_retired, i5_tokens):
        f(); print()
