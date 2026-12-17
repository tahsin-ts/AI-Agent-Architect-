# Tests for Q1-Q4 (graph runtime, workflow, keys, store). Mocks only.
# Run: python3 test_v2.py
import sqlite3
from minigraph import Graph, END, Runner, SqliteSaver
from effects import ERP, Mail, key_for, no_key
import po_agent, crash, sim, store

def raises(fn, exc):
    try: fn()
    except exc as e: return e
    raise AssertionError(f"expected {exc.__name__}")

YES = {"ok": True, "by": "j.okafor"}

def t_small_order_runs_to_end():
    erp, mail = ERP(), Mail()
    r = Runner(po_agent.build(erp, mail), SqliteSaver()).run(
        "t1", {"request": "Order 3 laptops"})
    assert r["status"] == "done" and r["state"]["amount"] == 4350
    assert r["state"]["by"] == "auto" and len(erp.pos) == 1

def t_big_order_pauses_at_approve():
    run = Runner(po_agent.build(ERP(), Mail()), SqliteSaver()).run
    r = run("t2", {"request": "Order 2 servers"})
    assert r["status"] == "interrupted" and r["node"] == "approve"
    assert r["payload"] == {"amount": 15800}

def t_resume_finishes_with_answer():
    erp = ERP(); saver = SqliteSaver()
    run = Runner(po_agent.build(erp, Mail()), saver).run
    run("t3", {"request": "Order 2 servers"})
    r = run("t3", resume=YES)
    assert r["status"] == "done" and r["state"]["by"] == "j.okafor"
    assert saver.latest("t3")["status"] == "done" and len(erp.pos) == 1

def t_reject_ends_without_po():
    erp = ERP(); run = Runner(po_agent.build(erp, Mail()),
                              SqliteSaver()).run
    run("t4", {"request": "Order 2 servers"})
    r = run("t4", resume={"ok": False, "by": "j.okafor"})
    assert r["status"] == "done" and erp.pos == []

def t_done_thread_is_not_rerun():
    erp = ERP(); run = Runner(po_agent.build(erp, Mail()),
                              SqliteSaver()).run
    run("t5", {"request": "Order 1 monitor"})
    run("t5", {"request": "Order 1 monitor"})
    assert len(erp.pos) == 1

def t_paused_node_reruns_from_first_line():
    mail = Mail(); run = Runner(po_agent.build(ERP(), mail),
                                SqliteSaver()).run
    run("t6", {"request": "Order 2 servers"}); run("t6", resume=YES)
    asks = [m for m in mail.outbox if m[0] == "manager"]
    assert len(asks) == 2              # without a key: asked twice

def t_key_drops_second_ask():
    mail = Mail(); run = Runner(po_agent.build(ERP(), mail, key_for),
                                SqliteSaver()).run
    run("t7", {"request": "Order 2 servers"}); run("t7", resume=YES)
    assert sum(1 for m in mail.outbox if m[0] == "manager") == 1

def t_erp_key_returns_first_po():
    erp = ERP()
    a = erp.create_po("Fabrikam", "server", 2, 15800, key="k")
    b = erp.create_po("Fabrikam", "server", 2, 15800, key="k")
    assert a == b == "PO-1000" and len(erp.pos) == 1 and erp.calls == 2

def t_crash_matrix_design_c_clean():
    for node in ["extract", "price", "approve", "issue_po", "notify"]:
        assert crash.trial("C", node) == {"pos": 1, "asks": 1,
                                          "vendor_mail": 1}, node

def t_crash_matrix_design_b_doubles_po():
    assert crash.trial("B", "issue_po")["pos"] == 2

def t_poison_request_raises_clear_error():
    e = raises(lambda: po_agent.mock_llm_extract("servers asap"),
               ValueError)
    assert "no quantity" in str(e)

def t_sim_design_c_no_extras():
    reqs = sim.requests()
    out = sim.run_design("C", reqs)
    assert out["pos"] == 200 and out["vendor"] == 200, out

def t_route_to_end():
    g = Graph("g", "1").start("a").node("a", lambda s, c: {"x": 1})
    g.route("a", lambda s: END)
    r = Runner(g, SqliteSaver()).run("t8", {})
    assert r == {"status": "done", "state": {"x": 1}}

def t_sql_queries_find_duplicates():
    db, q = store.load(), store.queries()
    dup = db.execute(q["duplicate_pos"], {"now": store.NOW}).fetchall()
    st = {r[0]: r[2] for r in
          db.execute(q["run_status"], {"now": store.NOW})}
    assert len(dup) == 10 and st.get("interrupted") == 8, (len(dup), st)

def t_sql_rejects_bad_status():
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    raises(lambda: db.execute("INSERT INTO checkpoint VALUES"
           "('t',0,'g','a','maybe','{}',0)"), sqlite3.IntegrityError)

def t_sql_rejects_bad_json():
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    raises(lambda: db.execute("INSERT INTO checkpoint VALUES"
           "('t',0,'g','a','running','{oops',0)"), sqlite3.IntegrityError)

if __name__ == "__main__":
    tests = [(k, v) for k, v in dict(globals()).items()
             if k.startswith("t_")]
    passed = 0
    for name, fn in tests:
        try: fn(); passed += 1; print(f"ok   {name[2:]}")
        except Exception as e: print(f"FAIL {name[2:]}: {e!r}")
    print(f"{passed}/{len(tests)} passed")
