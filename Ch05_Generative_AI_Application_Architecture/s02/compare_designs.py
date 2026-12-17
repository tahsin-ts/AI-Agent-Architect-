# Step 5.7: breaker + fallback (Q3) against hedged requests (hedge.py), on the Step 7 outage
# hour and on the hung-provider spell from incident 1. Interactive features only; deadlines from
# ROUTES. Mock providers; both hedged calls are billed in full [A].
from providers import Nimbus, Corvid
from gateway import Gateway, ROUTES
from hedge import HedgedGateway
from prod_gateway import ProdGateway
from traffic import traffic, MSGS
from incidents import load

FEATS = ("support_chat", "trip_planner", "email_triage")

DESIGNS = (("breaker+fallback", Gateway), ("hedged requests", HedgedGateway),
           ("Q5 production", ProdGateway))

def run(cls, nim, events):
    cor = Corvid()
    gw = cls({"nimbus": nim, "corvid": cor})
    for t, f, ten in events:
        if f in FEATS:
            gw.call(f, ten, MSGS, 300, t)
    return gw, nim, cor

def row(name, gw, nim, cor, window):
    rs = [r for r in gw.log if r["outcome"] != "quota"]
    on = sorted(r["latency_s"] for r in rs if r["outcome"] == "ok")
    ok_time = sum(r["outcome"] == "ok" and r["latency_s"] <= ROUTES[r["feature"]]["deadline"] for r in rs)
    hit = sum(1 for t, _ in nim.calls if window[0] <= t < window[1])
    print(f"  {name:18} on time {ok_time / len(rs):6.1%}   p95 {on[int(len(on) * .95)]:5.2f} s   "
          f"cost ${sum(r['cost_usd'] for r in rs):6.2f}   Nimbus calls while broken {hit:6,}   "
          f"Corvid calls {len(cor.calls):6,}")

if __name__ == "__main__":
    print("A. The Step 7 hour: Nimbus down from minute 15 to 30")
    ev = traffic()
    for name, cls in DESIGNS:
        row(name, *run(cls, Nimbus(), ev), (900, 1800))
    print("B. Hung provider: Nimbus 30 s slow for 5 minutes (incident 1 traffic, support chat)")
    ev = load({"support_chat": 200}, 10, start=600)
    for name, cls in DESIGNS:
        row(name, *run(cls, Nimbus(outage=None, slow=(780, 1080)), ev), (780, 1080))
    print("C. A normal hour, no failures")
    ev = traffic()
    for name, cls in DESIGNS:
        row(name, *run(cls, Nimbus(outage=None), ev), (0, 0))
