# Q2: a reverse proxy that behaves like a default ingress. It buffers
# the upstream response and forwards it in 16 KB blocks or at the
# end. With honour_header=True it passes the stream straight through
# when the response says "X-Accel-Buffering: no", as nginx does.
import asyncio

class Proxy:
    def __init__(self, upstream_port, honour_header=False,
                 block=16384):
        self.up, self.honour, self.block = (upstream_port,
                                            honour_header, block)

    async def handle(self, c_reader, c_writer):
        u_reader, u_writer = await asyncio.open_connection(
            "127.0.0.1", self.up)
        u_writer.write(await c_reader.readuntil(b"\r\n\r\n"))
        await u_writer.drain()
        head = await u_reader.readuntil(b"\r\n\r\n")
        stream = (self.honour
                  and b"x-accel-buffering: no" in head.lower())
        buf = head
        while True:
            chunk = await u_reader.read(4096)
            buf += chunk
            full = len(buf) >= self.block or not chunk
            if buf and (stream or full):
                c_writer.write(buf)
                await c_writer.drain()
                buf = b""
            if not chunk:
                break
        c_writer.close()
        u_writer.close()

async def serve(proxy, port):
    return await asyncio.start_server(proxy.handle, "127.0.0.1",
                                      port)
