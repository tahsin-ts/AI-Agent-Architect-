# Step 8: server CPU per streamed token, Q3 in-memory hub against Q5 shared store, with N planner
# streams open at once at the real pace (mock model). One process, local sockets; CPU time
# includes the test clients, so read the numbers as relative.
import asyncio, time
from resume import StreamHub, serve as hserve
from prod_server import ProdServer, serve as pserve
from model import MockModel
from client import get
import incidents

async def run(kind, n, port):
    if kind == "Q3 hub":
        srv = await hserve(StreamHub(MockModel()), port)
    else:
        srv = await pserve(ProdServer(incidents.fresh_db(), "pod-a", MockModel()), port)
    c0, w0 = time.process_time(), time.perf_counter()
    rs = await asyncio.gather(*[get(port, f"/plan/stream?id=s{i}&user=u") for i in range(n)])
    cpu, wall = time.process_time() - c0, time.perf_counter() - w0
    srv.close()
    toks = sum(r["kinds"].count("token") for r in rs)
    ttft = sorted(r["ttft"] for r in rs)
    return cpu, wall, toks, ttft[len(ttft) // 2], ttft[int(len(ttft) * .95)]

if __name__ == "__main__":
    print(f"{'server':12} {'streams':>7} {'tokens':>7} {'CPU s':>6} {'us/token':>9} {'wall s':>7} {'TTFT p50':>9} {'p95':>6}")
    port = 8480
    for kind in ("Q3 hub", "Q5 store"):
        for n in (50, 200):
            port += 1
            cpu, wall, toks, p50, p95 = asyncio.run(run(kind, n, port))
            print(f"{kind:12} {n:7} {toks:7,} {cpu:6.2f} {cpu / toks * 1e6:9.0f} {wall:7.2f} {p50:8.2f}s {p95:5.2f}s")
