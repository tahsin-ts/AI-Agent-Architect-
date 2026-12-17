# Test client used by measure.py and the tests: sends one GET, reads JSON or SSE, and records
# when the first text arrived, the whole answer, the event ids and any comment lines.
import asyncio, json, time

async def get(port, path, last_id=None, stop_after=None, headers=""):
    t0, first, toks, ids, comments, kinds = time.perf_counter(), None, [], [], 0, []
    r, w = await asyncio.open_connection("127.0.0.1", port)
    extra = f"Last-Event-ID: {last_id}\r\n" if last_id is not None else ""
    w.write(f"GET {path} HTTP/1.1\r\nHost: kestrel\r\n{extra}{headers}\r\n".encode())
    await w.drain()
    if path == "/plan":
        body = (await r.read()).split(b"\r\n\r\n", 1)[1]
        first = time.perf_counter() - t0
        toks = [json.loads(body)["itinerary"]]
    else:
        await r.readuntil(b"\r\n\r\n")
        kind = None
        while line := (await r.readline()).decode():
            if line.startswith(":"):
                comments += 1
            elif line.startswith("id: "):
                ids.append(int(line[4:]))
            elif line.startswith("event: "):
                kind = line[7:].strip(); kinds.append(kind)
            elif line.startswith("data: ") and kind == "token":
                first = first or time.perf_counter() - t0
                toks.append(json.loads(line[6:]))
                if stop_after and len(toks) >= stop_after:
                    break
            elif line.startswith("data: ") and kind in ("done", "error"):
                break
    w.close()
    return {"ttft": first, "total": time.perf_counter() - t0, "text": "".join(toks), "ids": ids,
            "comments": comments, "kinds": kinds}
