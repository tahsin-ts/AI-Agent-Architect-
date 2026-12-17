# Q3: generation runs in a background task per stream, apart from the
# connection. A reader can drop and come back with Last-Event-ID and
# get only what it missed. When nobody is reading for `grace` s, the
# model call is cancelled so we stop paying for tokens nobody sees.
import asyncio
from model import MockModel
from sse import SSE_HEAD, event

class StreamHub:
    def __init__(self, model=None, grace=0.5, reap=True):
        self.model, self.grace, self.reap = (model or MockModel(),
                                             grace, reap)
        self.streams = {}            # stream id -> state (one pod)

    def _start(self, sid):
        st = {"toks": [], "done": False, "readers": 0,
              "new": asyncio.Event()}
        async def produce():
            async for tok in self.model.stream():
                st["toks"].append(tok)
                st["new"].set()
            st["done"] = True
            st["new"].set()
        st["task"] = asyncio.create_task(produce())
        self.streams[sid] = st
        return st

    async def handle(self, reader, writer):
        head = (await reader.readuntil(b"\r\n\r\n")).decode()
        sid = head.split()[1].split("id=")[1]
        last = 0
        for line in head.split("\r\n"):
            if line.lower().startswith("last-event-id:"):
                last = int(line.split(":")[1])
        st = self.streams.get(sid) or self._start(sid)
        writer.write(SSE_HEAD)
        st["readers"] += 1
        gone = asyncio.create_task(reader.read(1))   # EOF = left
        try:
            while not gone.done():
                while last < len(st["toks"]):
                    last += 1                        # id = position
                    writer.write(event(last, "token",
                                       st["toks"][last - 1]).encode())
                await writer.drain()
                if st["done"]:
                    writer.write(event(last + 1, "done",
                                       {"tokens": last}).encode())
                    await writer.drain()
                    break
                st["new"].clear()
                await asyncio.wait(
                    [gone, asyncio.create_task(st["new"].wait())],
                    return_when=asyncio.FIRST_COMPLETED)
        except ConnectionError:
            pass
        finally:
            st["readers"] -= 1
            gone.cancel()
            writer.close()
            if self.reap and not st["done"]:
                asyncio.create_task(self._reap(st))

    async def _reap(self, st):
        await asyncio.sleep(self.grace)
        if st["readers"] == 0 and not st["done"]:
            st["task"].cancel()              # stop the model call

async def serve(hub, port):
    return await asyncio.start_server(hub.handle, "127.0.0.1", port)
