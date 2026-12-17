# A pass-through load balancer with an idle timeout, like a cloud LB set to its default: if no
# byte goes to the client for `idle` seconds, it closes both connections.
import asyncio

class IdleProxy:
    def __init__(self, upstream_port, idle=10.0):
        self.up, self.idle, self.cuts = upstream_port, idle, 0

    async def handle(self, c_reader, c_writer):
        u_reader, u_writer = await asyncio.open_connection("127.0.0.1", self.up)
        u_writer.write(await c_reader.readuntil(b"\r\n\r\n")); await u_writer.drain()
        try:
            while True:
                chunk = await asyncio.wait_for(u_reader.read(4096), self.idle)
                if not chunk:
                    break
                c_writer.write(chunk); await c_writer.drain()
        except asyncio.TimeoutError:
            self.cuts += 1
        except ConnectionError:
            pass
        c_writer.close(); u_writer.close()

async def serve(p, port):
    return await asyncio.start_server(p.handle, "127.0.0.1", port)
