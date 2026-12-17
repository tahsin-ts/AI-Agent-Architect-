# Step 5.5: four incidents from the streaming launch. Each runs the Q3 hub and the Q5 production
# server on real local sockets with the mock model (real time unless a speed factor is noted).
import asyncio, os, sqlite3, tempfile, sys
from resume import StreamHub, serve as hserve
from prod_server import ProdServer, serve as pserve
from idle_proxy import IdleProxy, serve as iserve
from model import MockModel, TOKENS
from client import get

def fresh_db():
    path = os.path.join(tempfile.mkdtemp(), "streams.db")
    con = sqlite3.connect(path); con.executescript(open("stream_schema.sql").read()); con.close()
    return path

def line(name, r, extra=""):
    end = r["kinds"][-1] if r["kinds"] and r["kinds"][-1] != "token" else "none (connection closed)"
    print(f"   {name:16} tokens {r['kinds'].count('token'):3} of {len(TOKENS)}, "
          f"end event: {end}{extra}")

async def i1_idle():
    print("1. Tool call: the planner checks train times for 12 s before token 40; the load balancer "
          "closes connections idle for 10 s")
    db = fresh_db()
    hub = StreamHub(MockModel(pause_at=40, pause_s=12.0))
    prod = ProdServer(db, "pod-a", MockModel(pause_at=40, pause_s=12.0))
    lb1, lb2 = IdleProxy(8431), IdleProxy(8432)
    s = [await hserve(hub, 8431), await pserve(prod, 8432), await iserve(lb1, 8441), await iserve(lb2, 8442)]
    r = await get(8441, "/plan/stream?id=i1")
    line("Q3 hub", r, f", LB cuts {lb1.cuts}")
    r = await get(8442, "/plan/stream?id=i1&user=u1")
    line("Q5 heartbeats", r, f", LB cuts {lb2.cuts}, heartbeats received {r['comments']}")
    for x in s: x.close()

async def i2_pods():
    print("2. Reconnect lands on another pod: drop after 60 tokens, come back 0.2 s later on pod B")
    a, b = StreamHub(), StreamHub()
    db = fresh_db()
    pa = ProdServer(db, "pod-a"); pb = ProdServer(db, "pod-b", pa.model)
    s = [await hserve(a, 8451), await hserve(b, 8452), await pserve(pa, 8453), await pserve(pb, 8454)]
    for name, pa_port, pb_port, models in (("Q3 hub", 8451, 8452, (a.model, b.model)),
                                           ("Q5 shared store", 8453, 8454, (pa.model,))):
        p1 = await get(pa_port, "/plan/stream?id=i2&user=u2", stop_after=60)
        await asyncio.sleep(0.2)
        p2 = await get(pb_port, "/plan/stream?id=i2&user=u2", last_id=p1["ids"][-1])
        await asyncio.sleep(7.0)                   # let any orphaned generation finish
        print(f"   {name:16} model calls {sum(m.calls for m in models)}, tokens billed "
              f"{sum(m.generated for m in models)}, first id from pod B {p2['ids'][0]}, "
              f"text after reconnect {len(p2['text'])} chars")
    for x in s: x.close()

async def i3_fail():
    print("3. The model stops with an error before token 150")
    db = fresh_db()
    hub, prod = StreamHub(MockModel(fail_at=150)), ProdServer(db, "pod-a", MockModel(fail_at=150))
    s = [await hserve(hub, 8461), await pserve(prod, 8462)]
    try:
        r = await asyncio.wait_for(get(8461, "/plan/stream?id=i3"), 10.0)
        line("Q3 hub", r)
    except asyncio.TimeoutError:
        print(f"   {'Q3 hub':16} {len(hub.streams['i3']['toks'])} tokens shown, then nothing: "
              f"client still waiting after 10 s, no end event")
    r = await get(8462, "/plan/stream?id=i3&user=u3")
    con = sqlite3.connect(db)
    print(f"   {'Q5 error event':16} {r['kinds'].count('token')} tokens, then event "
          f"'{r['kinds'][-1]}' id {r['ids'][-1]}; stored status "
          f"'{con.execute('SELECT status FROM streams').fetchone()[0]}'")
    for x in s: x.close()

async def i4_memory():
    print("4. Finished streams are never freed: 200 itineraries (model at 1/100 speed)")
    db = fresh_db()
    hub, prod = StreamHub(MockModel(speed=0.01)), ProdServer(db, "pod-a", MockModel(speed=0.01))
    s = [await hserve(hub, 8471), await pserve(prod, 8472)]
    await asyncio.gather(*[get(8471, f"/plan/stream?id=m{i}") for i in range(200)])
    await asyncio.gather(*[get(8472, f"/plan/stream?id=m{i}&user=u") for i in range(200)])
    held = sum(len(st["toks"]) for st in hub.streams.values())
    print(f"   {'Q3 hub':16} streams held in memory {len(hub.streams)}, tokens held {held:,}")
    con = sqlite3.connect(db)
    n0 = con.execute("SELECT COUNT(*) FROM stream_events").fetchone()[0]
    import time
    prod.expire(time.time() + 3601)
    n1 = con.execute("SELECT COUNT(*) FROM stream_events").fetchone()[0]
    print(f"   {'Q5 expiry':16} stored events {n0:,} -> {n1} one hour after the streams ended")
    for x in s: x.close()

if __name__ == "__main__":
    for f in (i1_idle, i2_pods, i3_fail, i4_memory):
        asyncio.run(f()); print()
