# Step 7 measurement (Q3): a user who closes the tab, and a connection that drops and comes back
# with Last-Event-ID. Real sockets, real time, mock model at the planner's pace.
import asyncio
from resume import StreamHub, serve
from client import get
from model import TOKENS

async def main():
    hub, leaky = StreamHub(), StreamHub(reap=False)
    servers = [await serve(hub, 8421), await serve(leaky, 8422)]
    print("user closes the tab after 30 tokens and does not come back:")
    for name, h, port in [("background task, no reaper", leaky, 8422),
                          ("background task, cancelled 0.5 s after the last reader left", hub, 8421)]:
        before = h.model.generated
        await get(port, f"/plan/stream?id=leave-{port}", stop_after=30)
        await asyncio.sleep(6.5)
        print(f"  {name:62} {h.model.generated - before:3} of {len(TOKENS)} tokens billed")
    print("\nconnection drops after 60 tokens; client reconnects 0.2 s later with Last-Event-ID: 60")
    calls = hub.model.calls
    p1 = await get(8421, "/plan/stream?id=drop-1", stop_after=60)
    await asyncio.sleep(0.2)
    p2 = await get(8421, "/plan/stream?id=drop-1", last_id=p1["ids"][-1])
    ids = p1["ids"] + p2["ids"][:-1]               # last id is the done event
    print(f"  token events received {len(ids)}, duplicates {len(ids) - len(set(ids))}, "
          f"first id after reconnect {p2['ids'][0]}, model calls {hub.model.calls - calls}, "
          f"text matches {p1['text'] + p2['text'] == ''.join(TOKENS)}")
    for s in servers:
        s.close()

if __name__ == "__main__":
    asyncio.run(main())
