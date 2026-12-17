# Real values for the dry-run tables in Steps 5.1-5.7: each listing run on one sample input,
# printing the state after each step. Run: python3 dryrun.py
import random, sqlite3
from guard import DB, run_guarded, Blocked, authorizer
from validate import validate, control_total, grain_hints
from agent import answer
from mock_model import ScriptedModel
from questions import EVAL, ITEMS_FANOUT, P3, Q3, DONE
from scope import connect_as, run_scoped
from guards import retry, Breaker, Transient, BreakerOpen
from mock_api import ModelAPI, FakeClock
from prod_agent import Desk
from deliver import deliver
from chat_service import ChatService
from metric_api import compile_query

db = sqlite3.connect(DB)
one = lambda sql, *a: db.execute(sql, a).fetchone()
print("== 5.1 Q1 SQL, North only ==")
print("completed Q3 North orders:", one(f"SELECT COUNT(*) FROM orders o JOIN customers c ON c.id=o.customer_id "
      f"WHERE c.region='North' AND {DONE} AND {Q3}")[0])
print("item rows for them:", one(f"SELECT COUNT(*) FROM order_items i JOIN orders o ON o.id=i.order_id "
      f"JOIN customers c ON c.id=o.customer_id WHERE c.region='North' AND {DONE} AND {Q3}")[0])
print("items CTE rows (all orders):", one("SELECT COUNT(DISTINCT order_id) FROM order_items")[0],
      "| order_items rows:", one("SELECT COUNT(*) FROM order_items")[0])
print("example order with 4 items:", one("SELECT order_id, COUNT(*), SUM(qty) FROM order_items "
      "GROUP BY order_id HAVING COUNT(*)=4 ORDER BY order_id LIMIT 1"),
      one("SELECT amount FROM orders WHERE id=(SELECT order_id FROM order_items GROUP BY order_id "
          "HAVING COUNT(*)=4 ORDER BY order_id LIMIT 1)"))

print("\n== 5.2 guard ==")
seen = []
def spy(*a):
    r = authorizer(*a); seen.append((a[0], a[1], a[2], r)); return r
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); c.set_authorizer(spy)
try: c.execute("SELECT region, email FROM customers LIMIT 3")
except sqlite3.DatabaseError as e: print("email query:", e)
print("authorizer calls:", [(s[1], s[2], 'DENY' if s[3] else 'OK') for s in seen if s[1]])
for sql in ("SELECT id FROM orders", "SELECT COUNT(*) FROM orders"):
    try: print(sql, "->", run_guarded(sql)[1][:1])
    except Blocked as e: print(sql, "->", e)

print("\n== 5.3 validate, fan-out SQL ==")
cols, rows = run_guarded(ITEMS_FANOUT)
print("rows:", rows)
print("sum:", round(sum(r[1] for r in rows), 2), "control:", control_total("revenue", P3, db))
print("hints:", grain_hints(ITEMS_FANOUT, db))
print("order_items n, distinct order_id:", one("SELECT COUNT(*), COUNT(DISTINCT order_id) FROM order_items"))

print("\n== 5.4 loop, Q2 ==")
q, _, cands = EVAL["Q2"]
m = ScriptedModel(cands); res = answer(q, m, db=db)
for n, p in res["log"]: print(f"attempt {n}:", p)
print("status", res["status"], "badge", res["badge"], "rows", res["rows"][:2])
print("feedback the model saw on try 2:", repr(m.prompts[1]))

print("\n== 5.5a scope, Nadia (North) ==")
g, t, v = connect_as({"id": "u-nadia", "region": "North"})
print("data_version:", v)
print("temp views:", [r[0] for r in g.execute("SELECT name FROM temp.sqlite_master") ] if False else
      [r[0] for r in t.execute("SELECT name FROM sqlite_temp_master WHERE type='view'")])
print("Q1 fixed SQL in scope:", run_scoped(g, EVAL["Q1"][1])[1])
print("customers visible:", run_scoped(g, "SELECT COUNT(*) FROM customers")[1],
      "of", one("SELECT COUNT(*) FROM customers"))
print("control in scope:", control_total("revenue", P3, t))

print("\n== 5.5b retry + breaker ==")
clk, waits, n = FakeClock(), [], [0]
def flaky():
    n[0] += 1
    if n[0] <= 2: raise Transient(["HTTP 429", "timeout after 20 s"][n[0]-1])
    return "SQL"
print("retry ->", retry(flaky, clock=clk, rng=random.Random(7), waits=waits), "waits", waits, "t", round(clk.t, 3))
clk = FakeClock(); b = Breaker("warehouse", clock=clk)
def bad(): raise Transient("503 warehouse busy")
for i in range(5):
    try: b.call(bad)
    except (Transient, BreakerOpen) as e: print(f"call {i+1} t={clk.t}: {type(e).__name__} {e} -> state {b.state}, fails {b.fails}")
clk.t = 31
print("t=31 trial:", b.call(lambda: "ok"), "state", b.state)

print("\n== 5.5c Desk.ask, Nadia then Sam ==")
logs = []
d = Desk(ModelAPI(), clock=FakeClock(), rng=random.Random(7), log=logs.append)
for u in ({"id": "u-nadia", "region": "North"}, {"id": "u-sam", "region": "South"}, {"id": "u-nadia", "region": "North"}):
    r = d.ask(u, EVAL["Q1"][0])
    print(u["id"], "key", d.key(u, EVAL["Q1"][0], v), r["status"], r["badge"], r["rows"], "hit", r["cache_hit"],
          "tokens left", round(d.buckets[u["id"]].tokens, 2))
print("log:", logs)
print("audit:", d.audit.execute("SELECT id, user_id, scope, status, attempts, model_calls, cache_hit FROM questions").fetchall())
print("attempts:", [(q, n, p[:60]) for q, n, s, p in d.audit.execute("SELECT * FROM attempts")])

print("\n== 5.5d deliver ==")
chat, ob = ChatService(), sqlite3.connect(":memory:")
res = Desk(ModelAPI(), clock=FakeClock()).ask({"id": "u-fin", "region": None}, EVAL["Q1"][0]) if False else \
      Desk(ModelAPI(), clock=FakeClock(), log=lambda *a: None).ask({"id": "u-fin", "region": None}, EVAL["Q1"][0])
try: deliver("rev", "2026-W41", res, chat, ob, crash="after_post")
except SystemExit as e: print("try 1:", e, "| posts", len(chat.posts), "| outbox", ob.execute("SELECT * FROM outbox").fetchall())
print("try 2:", deliver("rev", "2026-W41", res, chat, ob), "| posts", len(chat.posts), "| outbox",
      ob.execute("SELECT key, msg_id FROM outbox").fetchall())
print("try 3:", deliver("rev", "2026-W41", res, chat, ob), "| posts", len(chat.posts))

print("\n== 5.7 compiler, Q1 intent ==")
sql = compile_query(["revenue", "units"], ["region"], P3)
print(sql)
print(run_guarded(sql)[1])
