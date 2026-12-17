# Q5: the production stream server. Stream state lives in a shared
# store (SQLite here, Postgres or Redis in production), so any pod can
# resume any stream. Adds heartbeats, an error event, a reaper that
# works across pods, and expiry of finished streams.
import asyncio, json, sqlite3, time
from model import MockModel, ModelError
from sse import SSE_HEAD, event

class ProdServer:
    def __init__(self, db, pod, model=None, heartbeat=5.0,
                 grace=0.5, poll=0.02):
        self.db = sqlite3.connect(db, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.pod, self.model = pod, model or MockModel()
        self.hb, self.grace, self.poll = heartbeat, grace, poll

    def _q(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def _start(self, sid, user):
        now = time.time()
        self._q("INSERT INTO streams (stream_id, user_id, pod,"
                " started_at, last_read_at) VALUES (?,?,?,?,?)",
                sid, user, self.pod, now, now)
        asyncio.create_task(self._produce(sid))

    async def _produce(self, sid):
        n, status = 0, "done"
        try:
            async for tok in self.model.stream():
                n += 1
                self._q("INSERT INTO stream_events VALUES (?,?,?,?)",
                        sid, n, "token", json.dumps(tok))
                self._q("UPDATE streams SET tokens = ?, first_token_at"
                        " = COALESCE(first_token_at, ?) WHERE"
                        " stream_id = ?", n, time.time(), sid)
                (last,), = self._q("SELECT last_read_at FROM streams"
                                   " WHERE stream_id = ?", sid)
                if time.time() - last > self.grace:
                    status = "cancelled"         # nobody is reading
                    break
            kind, data = "done", {"tokens": n}
        except ModelError as e:
            status, kind = "failed", "error"
            data = {"tokens": n, "message": str(e), "retry": True}
        if status != "cancelled":
            self._q("INSERT INTO stream_events VALUES (?,?,?,?)",
                    sid, n + 1, kind, json.dumps(data))
        self._q("UPDATE streams SET status = ?, finished_at = ?"
                " WHERE stream_id = ?", status, time.time(), sid)

    async def handle(self, reader, writer):
        head = (await reader.readuntil(b"\r\n\r\n")).decode()
        query = head.split()[1].split("?")[1]
        args = dict(p.split("=") for p in query.split("&"))
        sid, last = args["id"], 0
        for line in head.split("\r\n"):
            if line.lower().startswith("last-event-id:"):
                last = int(line.split(":")[1])
        if not self._q("SELECT 1 FROM streams WHERE stream_id = ?",
                       sid):
            self._start(sid, args.get("user", "?"))
        writer.write(SSE_HEAD)
        gone = asyncio.create_task(reader.read(1))
        quiet = time.monotonic()
        try:
            while not gone.done():
                self._q("UPDATE streams SET last_read_at = ? WHERE"
                        " stream_id = ?", time.time(), sid)
                rows = self._q("SELECT seq, kind, data FROM"
                               " stream_events WHERE stream_id = ?"
                               " AND seq > ? ORDER BY seq", sid, last)
                for seq, kind, data in rows:
                    writer.write(event(seq, kind,
                                       json.loads(data)).encode())
                    last = seq
                if rows:
                    quiet = time.monotonic()
                elif self._ended(sid):               # reaped earlier
                    writer.write(event(last + 1, "error", {
                        "message": "stream ended", "retry": True
                    }).encode())
                    rows = [(last + 1, "error", "")]
                elif time.monotonic() - quiet >= self.hb:
                    writer.write(b": ping\n\n")  # keeps proxies happy
                    quiet = time.monotonic()
                await writer.drain()
                if rows and rows[-1][1] in ("done", "error"):
                    break
                await asyncio.wait([gone], timeout=self.poll)
        except ConnectionError:
            pass
        finally:
            gone.cancel()
            writer.close()

    def _ended(self, sid):
        (status,), = self._q("SELECT status FROM streams WHERE"
                             " stream_id = ?", sid)
        return status == "cancelled"

    def expire(self, now, keep=3600):
        old = "SELECT stream_id FROM streams WHERE status <> " \
              "'running' AND finished_at < ?"
        self._q(f"DELETE FROM stream_events WHERE stream_id IN"
                f" ({old})", now - keep)
        self._q(f"DELETE FROM streams WHERE stream_id IN ({old})",
                now - keep)

async def serve(srv, port):
    return await asyncio.start_server(srv.handle, "127.0.0.1", port)
