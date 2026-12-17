# Step 7 measurement (Q1 + Q2): time to first visible text and to the whole answer, in real time
# on local sockets, for the JSON endpoint, SSE direct, SSE behind a buffering ingress, and SSE
# behind an ingress that honours X-Accel-Buffering. Model mocked at the real planner's pace.
import asyncio
from sse import PlannerApp, serve
from proxy import Proxy, serve as pserve
from client import get
from model import TOKENS

async def main():
    app = PlannerApp()
    servers = [await serve(app, 8401), await pserve(Proxy(8401), 8411),
               await pserve(Proxy(8401, honour_header=True), 8412)]
    print(f"itinerary: {len(TOKENS)} tokens; mock model: first token 0.45 s, then 18 ms a token\n")
    print(f"{'path':44} {'first text':>10} {'whole answer':>13}")
    for name, port, path in [("JSON endpoint (before)", 8401, "/plan"),
                             ("SSE, direct", 8401, "/plan/stream"),
                             ("SSE through the default ingress (buffers)", 8411, "/plan/stream"),
                             ("SSE through ingress honouring the header", 8412, "/plan/stream")]:
        r = await get(port, path)
        assert r["text"] == "".join(TOKENS)
        print(f"{name:44} {r['ttft']:9.2f}s {r['total']:12.2f}s")
    for s in servers:
        s.close()

if __name__ == "__main__":
    asyncio.run(main())
