# Tests for Q1-Q4 of Scenario 06. Mocks only. Run: python3 test_v2.py
import sqlite3, sys; sys.path.append("../s04")
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
import po_agent, deploy_sim, store
from po_v2 import build_v2, Ledger
from versioning import VersionedRunner, Migration

YES = {"ok": True, "by": "j.okafor"}
REQ = {"request": "Order 2 servers", "team": 4, "requester": "u4"}

def raises(fn, exc):
    try: fn()
    except exc as e: return e
    raise AssertionError(f"expected {exc.__name__}")

def v2_runner(budget=230000):
    erp, mail, s = ERP(), Mail(), SqliteSaver()
    g = build_v2(erp, mail, Ledger({4: budget}), key_for)
    return VersionedRunner([g], s, "pin"), erp, mail

def t_v2_prices_in_cents():
    vr, erp, _ = v2_runner()
    r = vr.run("a", REQ)
    assert r["status"] == "interrupted" and r["node"] == "manager_approval"
    assert vr.saver.latest("a")["state"]["amount_cents"] == 1580000

def t_v2_holds_over_budget():
    vr, erp, mail = v2_runner(budget=10000)
    r = vr.run("b", REQ)
    assert r["status"] == "done" and r["state"]["in_budget"] is False
    assert erp.pos == [] and mail.outbox[0][0] == "finance"

def t_v2_issue_spends_budget():
    erp, led = ERP(), Ledger({4: 20000})
    vr = VersionedRunner([build_v2(erp, Mail(), led, key_for)],
                         SqliteSaver(), "pin")
    vr.run("c", REQ); vr.run("c", resume=YES)
    assert erp.pos[0]["amount"] == 15800 and led.left[4] == 420000

def t_v2_small_order_auto():
    vr, erp, _ = v2_runner()
    r = vr.run("d", dict(REQ, request="Order 2 laptops"))
    assert r["status"] == "done" and r["state"]["by"] == "auto"

def t_naive_mode_keyerror():
    o = deploy_sim.deploy("naive")
    assert o["errors"] == 212 and "approve" in o["first_error"]

def t_pin_issues_over_budget():
    o = deploy_sim.deploy("pin")
    assert o["issued"] == 212 and o["over_budget_issued"] == 36

def t_migrate_holds_instead():
    o = deploy_sim.deploy("migrate")
    assert o["issued"] + o["held"] == 212 and o["over_budget_issued"] == 0
    assert o["asks"] == 212            # the key drops the second ask

def t_migration_maps_node_and_cents():
    node, st = deploy_sim.MIG.apply("approve", {"amount": 15800})
    assert node == "budget_check" and st == {"amount_cents": 1580000}

def t_migration_unknown_node_raises():
    raises(lambda: deploy_sim.MIG.apply("legal_review", {}), LookupError)

def t_migration_does_not_touch_input():
    s = {"amount": 1}; deploy_sim.MIG.apply("price", s)
    assert s == {"amount": 1}

def t_pin_mode_uses_recorded_version():
    erp, mail, s = ERP(), Mail(), SqliteSaver()
    v1 = po_agent.build(erp, mail, key_for)
    Runner(v1, s).run("e", REQ)
    v2 = build_v2(erp, mail, Ledger({4: 1}), key_for)
    r = VersionedRunner([v1, v2], s, "pin").run("e", resume=YES)
    assert r["graph"] == "purchase_order@1" and len(erp.pos) == 1

def t_sql_stranded_and_check():
    db, q = store.load(), store.queries()
    p = {"new": "purchase_order@2"}
    assert db.execute(q["stranded_by_release"], p).fetchall() == \
        [("purchase_order@1", "approve", 212)]
    rows = db.execute(q["migration_check"], p).fetchall()
    assert rows[0][2] == 25 and sum(r[2] for r in rows[1:]) == 0

def t_sql_rejects_bad_status():
    db = sqlite3.connect(":memory:")
    db.executescript(open("schema.sql").read())
    raises(lambda: db.execute("INSERT INTO checkpoint VALUES"
           "('t',0,'g','a','paused','{}',0)"), sqlite3.IntegrityError)

if __name__ == "__main__":
    tests = [(k, v) for k, v in dict(globals()).items()
             if k.startswith("t_")]
    passed = 0
    for name, fn in tests:
        try: fn(); passed += 1; print(f"ok   {name[2:]}")
        except Exception as e: print(f"FAIL {name[2:]}: {e!r}")
    print(f"{passed}/{len(tests)} passed")
