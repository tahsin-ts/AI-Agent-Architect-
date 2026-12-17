# Q1: the trip planner's endpoint, before and after. GET /plan waits
# for the whole itinerary and sends JSON. GET /plan/stream sends each
# token as a Server-Sent Event the moment the model produces it.
import asyncio, json
from model import MockModel

def event(eid, kind, data):
    """One SSE event: id line, event line, data line, blank line."""
    return f"id: {eid}\nevent: {kind}\ndata: {json.dumps(data)}\n\n"

SSE_HEAD = (b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/event-stream\r\n"
            b"Cache-Control: no-cache\r\n"
            b"X-Accel-Buffering: no\r\n\r\n")    # proxies: no buffering

class PlannerApp:
    def __init__(self, model=None):
        self.model = model or MockModel()

    async def handle(self, reader, writer):
        head = await reader.readuntil(b"\r\n\r\n")
        path = head.split(b" ")[1].decode()
        try:
            if path == "/plan":
                await self.plan_json(writer)
            else:
                await self.plan_stream(writer)
        except ConnectionError:
            pass                                # the user went away
        finally:
            writer.close()

    async def plan_json(self, writer):          # BEFORE
        text = "".join([t async for t in self.model.stream()])
        body = json.dumps({"itinerary": text}).encode()
        writer.write(b"HTTP/1.1 200 OK\r\n"
                     b"Content-Type: application/json\r\n"
                     b"Content-Length: %d\r\n\r\n" % len(body) + body)
        await writer.drain()

    async def plan_stream(self, writer):        # AFTER
        writer.write(SSE_HEAD)
        n = 0
        async for tok in self.model.stream():
            n += 1
            writer.write(event(n, "token", tok).encode())
            await writer.drain()                # flush now, not later
        writer.write(event(n + 1, "done", {"tokens": n}).encode())
        await writer.drain()

async def serve(app, port):
    return await asyncio.start_server(app.handle, "127.0.0.1", port)
