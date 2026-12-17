# Tests for Scenario 04 (Q1-Q5, 5.6, 5.7) on local sockets, model at 1/50 speed.
# Run: python3 test_v2.py
import asyncio, sqlite3, time
from model import MockModel, TOKENS
from sse import PlannerApp, serve, event
from proxy import Proxy, serve as pserve
from resume import StreamHub, serve as hserve
from prod_server import ProdServer, serve as prserve
from idle_proxy import IdleProxy, serve as iserve
from client import get
from coalesce import coalesce, coalesce_buggy
from polling import run_polling
import stream_store, incidents
from debug_ids import session, FULL

FAST = 0.02
FULL_TEXT = "".join(TOKENS)
def m(**k): return MockModel(speed=FAST, **k)

async def with_servers(starts, body):
    servers = [await s for s in starts]
    try:
        return await body()
    finally:
        for s in servers: s.close()

def t_event_format():
    assert event(3, "token", "hi") == 'id: 3\nevent: token\ndata: "hi"\n\n'

def t_json_and_sse_same_text():
    app = PlannerApp(m())
    async def body():
        a, b = await get(9001, "/plan"), await get(9001, "/plan/stream")
        return a["text"], b["text"], b["kinds"][-1], b["ids"][-1]
    a, b, k, last = asyncio.run(with_servers([serve(app, 9001)], body))
    assert a == b == FULL_TEXT and k == "done" and last == 325

def t_sse_first_text_early():
    app = PlannerApp(m())
    r = asyncio.run(with_servers([serve(app, 9002)], lambda: get(9002, "/plan/stream")))
    assert r["ttft"] < r["total"] / 5

def t_buffering_proxy_delays_first_text():
    app = PlannerApp(m())
    async def body():
        return await get(9013, "/plan/stream"), await get(9014, "/plan/stream")
    buf, ok = asyncio.run(with_servers([serve(app, 9003), pserve(Proxy(9003), 9013),
                                        pserve(Proxy(9003, honour_header=True), 9014)], body))
    assert buf["ttft"] > 0.8 * buf["total"] and ok["ttft"] < ok["total"] / 5

def t_resume_no_duplicates():
    hub = StreamHub(m(), grace=0.5)
    async def body():
        p1 = await get(9004, "/plan/stream?id=r", stop_after=60)
        p2 = await get(9004, "/plan/stream?id=r", last_id=p1["ids"][-1])
        return p1, p2
    p1, p2 = asyncio.run(with_servers([hserve(hub, 9004)], body))
    assert p1["text"] + p2["text"] == FULL_TEXT and p2["ids"][0] == 61 and hub.model.calls == 1

def t_reaper_stops_billing():
    hub = StreamHub(m(), grace=0.05)
    async def body():
        await get(9005, "/plan/stream?id=x", stop_after=30)
        await asyncio.sleep(0.3)
    asyncio.run(with_servers([hserve(hub, 9005)], body))
    assert hub.model.generated < 200

def t_sql_resume_and_expire():
    con, q = stream_store.load(), stream_store.queries()
    rows = con.execute(q["resume"], {"sid": "s0001", "last": 300}).fetchall()
    assert [r[0] for r in rows] == list(range(301, 325))
    assert all(r[3] >= 30 for r in con.execute(q["abandoned"], {"now": stream_store.NOW}))

def t_sql_status_check():
    con = stream_store.load()
    try:
        con.execute("INSERT INTO streams (stream_id, user_id, pod, status, started_at) VALUES ('z','u','p','lost',0)")
        assert False
    except sqlite3.IntegrityError:
        pass

def t_prod_resume_on_other_pod():
    db = incidents.fresh_db()
    a = ProdServer(db, "pod-a", m()); b = ProdServer(db, "pod-b", a.model)
    async def body():
        p1 = await get(9006, "/plan/stream?id=p&user=u", stop_after=60)
        return p1, await get(9007, "/plan/stream?id=p&user=u", last_id=p1["ids"][-1])
    p1, p2 = asyncio.run(with_servers([prserve(a, 9006), prserve(b, 9007)], body))
    assert p1["text"] + p2["text"] == FULL_TEXT and a.model.calls == 1

def t_prod_heartbeat_survives_idle_lb():
    db = incidents.fresh_db()
    srv = ProdServer(db, "pod-a", MockModel(speed=FAST, pause_at=40, pause_s=50.0), heartbeat=0.2)  # 1.0 s gap
    lb = IdleProxy(9008, idle=0.5)
    r = asyncio.run(with_servers([prserve(srv, 9008), iserve(lb, 9018)],
                                 lambda: get(9018, "/plan/stream?id=h&user=u")))
    assert r["text"] == FULL_TEXT and r["comments"] >= 3 and lb.cuts == 0

def t_prod_error_event():
    db = incidents.fresh_db()
    srv = ProdServer(db, "pod-a", m(fail_at=150))
    r = asyncio.run(with_servers([prserve(srv, 9009)], lambda: get(9009, "/plan/stream?id=e&user=u")))
    assert r["kinds"][-1] == "error" and r["ids"][-1] == 151

def t_prod_expire():
    db = incidents.fresh_db()
    srv = ProdServer(db, "pod-a", m())
    asyncio.run(with_servers([prserve(srv, 9010)], lambda: get(9010, "/plan/stream?id=x&user=u")))
    srv.expire(time.time() + 3601)
    assert sqlite3.connect(db).execute("SELECT COUNT(*) FROM stream_events").fetchone()[0] == 0

def t_coalesce_ids_are_offsets():
    timed = [(0.45 + i * 0.018, t) for i, t in enumerate(TOKENS)]
    ids = [i for i, _ in coalesce(timed)]
    assert ids[-1] == 324 and ids == sorted(set(ids)) and len(ids) < 120

def t_resume_after_coalesce():
    assert session(coalesce)[3] == FULL and session(coalesce_buggy)[3] != FULL

def t_polling_slower_first_text():
    timed = [(0.45 + i * 0.018, t) for i, t in enumerate(TOKENS)]
    r = run_polling(timed, 1.0)
    assert r["first_text_s"] == 1.0 and r["polls"] == 7

if __name__ == "__main__":
    tests = [(k, v) for k, v in dict(globals()).items() if k.startswith("t_")]
    passed = 0
    for name, fn in tests:
        try:
            fn(); passed += 1; print(f"ok   {name[2:]}")
        except Exception as e:
            print(f"FAIL {name[2:]}: {e!r}")
    print(f"{passed}/{len(tests)} passed")
