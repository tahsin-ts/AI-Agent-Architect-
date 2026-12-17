# Tests for the Q5 production runner, the 5.6 key fix and the 5.7
# lookup alternative. Run: python3 test_prod.py
from effects import ERP, Mail, key_for
from prod_runner import ProdRunner, Conflict, MAX_TRIES
from lookup import LaggyERP, issue_po_lookup
import po_agent, debug_key, compare_designs

APP = {"lab": ["j.okafor", "r.chen"], "backup": ["finance.ops"]}
BIG = {"request": "Order 2 servers", "team": "lab",
       "requester": "a.silva"}

def prod(t=None):
    erp, mail, clock = ERP(), Mail(), t if t is not None else [0.0]
    p = ProdRunner(po_agent.build(erp, mail, key_for), mail, APP,
                   lambda: clock[0])
    return p, erp, mail, clock

def raises(fn, exc):
    try: fn()
    except exc as e: return e
    raise AssertionError(f"expected {exc.__name__}")

def t_approve_issues_one_po():
    p, erp, _, _ = prod()
    assert p.run("r1", BIG) == "interrupted"
    assert p.decide("r1", {"id": "d1", "ok": True,
                           "by": "j.okafor"}) == "done"
    assert len(erp.pos) == 1

def t_same_decision_id_is_repeat():
    p, erp, _, _ = prod(); p.run("r2", BIG)
    d = {"id": "d1", "ok": True, "by": "j.okafor"}
    assert p.decide("r2", d) == "done" and p.decide("r2", d) == "repeat"
    assert len(erp.pos) == 1

def t_second_decision_conflicts():
    p, _, _, _ = prod(); p.run("r3", BIG)
    p.decide("r3", {"id": "d1", "ok": True, "by": "j.okafor"})
    assert p.decide("r3", {"id": "d2", "ok": False,
                           "by": "r.chen"}) == "conflict"

def t_stale_writer_gets_conflict():
    p, _, _, _ = prod(); p.run("r4", BIG)
    stale = p.latest("r4")
    p.decide("r4", {"id": "d1", "ok": True, "by": "j.okafor"})
    raises(lambda: p.run("r4", resume={"ok": False, "by": "r.chen"},
                         stale=stale), Conflict)

def t_requester_cannot_approve():
    p, erp, _, _ = prod(); p.run("r5", BIG)
    assert p.decide("r5", {"id": "x", "ok": True,
                           "by": "a.silva"}) == "forbidden"
    assert erp.pos == []

def t_stranger_cannot_approve():
    p, _, _, _ = prod(); p.run("r6", BIG)
    assert p.decide("r6", {"id": "x", "ok": True,
                           "by": "intern7"}) == "forbidden"

def t_poison_fails_after_max_tries_and_tells():
    p, _, mail, _ = prod()
    bad = dict(BIG, request="Order servers asap")
    for _ in range(MAX_TRIES - 1):
        raises(lambda: p.run("r7", bad), ValueError)
    assert p.run("r7", bad) == "failed"
    assert any(to == "a.silva" and "no quantity" in txt
               for to, txt in mail.outbox)

def t_reminder_then_escalation_then_backup_approves():
    p, erp, mail, clock = prod(); p.run("r8", BIG)
    clock[0] = 50 * 3600; p.tick()
    assert any("reminder r8" in t for _, t in mail.outbox)
    clock[0] = 100 * 3600; p.tick()
    assert any(to == "finance.ops" for to, _ in mail.outbox)
    assert p.decide("r8", {"id": "b1", "ok": True,
                           "by": "finance.ops"}) == "done"
    assert len(erp.pos) == 1

def t_expires_after_two_weeks():
    p, erp, mail, clock = prod(); p.run("r9", BIG)
    clock[0] = 15 * 24 * 3600; p.tick()
    assert p.latest("r9")["status"] == "failed"
    assert any("expired" in t for _, t in mail.outbox)
    assert p.decide("r9", {"id": "late", "ok": True,
                           "by": "j.okafor"}) == "conflict"

def t_large_value_goes_to_blob():
    p, _, _, _ = prod()
    p.run("r10", dict(BIG, quote_pdf="Q" * 10_000))
    ref = p.latest("r10")["state"]["quote_pdf"]
    assert ref.startswith("blob:") and len(p.blobs[ref]) == 10_000

def t_reminder_sent_once():
    p, _, mail, clock = prod(); p.run("r11", BIG)
    for h in (50, 60, 70): clock[0] = h * 3600; p.tick()
    assert sum("reminder" in t for _, t in mail.outbox) == 1

def t_key_fix_gives_new_po_after_cancel():
    erp, mail, cancels = debug_key.month(debug_key.key_fix)
    assert len(erp.pos) == 60 + len(cancels)
    assert debug_key.check(erp, mail) == []

def t_old_key_mails_cancelled_pos():
    erp, mail, cancels = debug_key.month(debug_key.key_v14)
    assert len(debug_key.check(erp, mail)) == len(cancels) == 5

def t_lookup_finds_existing_po():
    erp = LaggyERP(lag=1)
    s = {"vendor": "Fabrikam", "amount": 15800}
    a = issue_po_lookup(erp, "req-1", s, now=0)
    b = issue_po_lookup(erp, "req-1", s, now=30)
    assert a == ("PO-1000", "created") and b == ("PO-1000", "found")

def t_lookup_misses_inside_index_lag():
    erp = LaggyERP(lag=60)
    s = {"vendor": "Fabrikam", "amount": 15800}
    issue_po_lookup(erp, "req-1", s, now=0)
    assert issue_po_lookup(erp, "req-1", s, now=30)[1] == "created"

def t_keys_beat_lookup_in_all_three_cases():
    for lag, c, d in [(1, .3, 0), (60, .3, 0), (1, 0, .05)]:
        assert compare_designs.run("keys", lag, c, d)[0] == 0

if __name__ == "__main__":
    tests = [(k, v) for k, v in dict(globals()).items()
             if k.startswith("t_")]
    passed = 0
    for name, fn in tests:
        try: fn(); passed += 1; print(f"ok   {name[2:]}")
        except Exception as e: print(f"FAIL {name[2:]}: {e!r}")
    print(f"{passed}/{len(tests)} passed")
