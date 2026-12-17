# Tests for the Q5 release path, the 5.6 budget fix and the 5.7
# restart alternative. Run: python3 test_prod.py
import sys; sys.path.append("../s04")
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
import po_agent, deploy_sim, store, replay, debug_budget
import incidents, compare_designs
from po_v2 import build_v2, Ledger
from versioning import VersionedRunner
from release import Fenced

def raises(fn, exc):
    try: fn()
    except exc as e: return e
    raise AssertionError(f"expected {exc.__name__}")

def t_replay_blocks_draft():
    g = replay.gate(store.draft, replay.recorded())
    assert not g["ship"] and g["unexpected"] == 300

def t_replay_passes_fix():
    g = replay.gate(deploy_sim.to_cents, replay.recorded())
    assert g["ship"] and g["changed"] == 29 and g["unexpected"] == 0

def t_migrate_moves_all_212():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world()
    assert rel.migrate(th)["migrated"] == 212
    assert {saver.latest(t)["graph"] for t in th} == {v2.tag}

def t_bad_batch_halts_and_restores():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world(
        store.draft)
    r = rel.migrate(th)
    assert r["migrated"] == 0 and r["halted_at"][0] == 1
    assert all(saver.latest(t)["graph"] == v1.tag for t in th)

def t_no_mapping_is_held():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world()
    cp = saver.latest(th[0])
    saver.put(th[0], cp["step"] + 1, v1.tag, "legal_review",
              cp["state"], "interrupted")
    r = rel.migrate(th)
    assert r["held"] == 1 and r["migrated"] == 211
    assert saver.latest(th[0])["status"] == "held" and ops.outbox

def t_rollback_before_effects():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world()
    rel.migrate(th)
    assert rel.rollback(th[0]) == "rolled back"
    assert saver.latest(th[0])["graph"] == v1.tag

def t_no_rollback_after_po():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world()
    rel.migrate(th)
    vr = VersionedRunner([v1, v2], saver, "pin")
    issued = None
    for t in th:
        before = len(erp.pos)
        r = vr.run(t, resume=deploy_sim.YES)
        if r["status"] == "interrupted":
            vr.run(t, resume=deploy_sim.YES)
        if len(erp.pos) > before: issued = t; break
    assert rel.rollback(issued).startswith("too late")

def t_fence_refuses_old_worker():
    erp, mail, saver, th, v1, v2, mig, rel, ops = incidents.world()
    raises(lambda: rel.start(v1.tag, "x", {}, None), Fenced)

def t_preflight_finds_unmapped():
    *_, rel, ops = incidents.world(node_map={"approve": "budget_check"})
    r = rel.preflight([("purchase_order@1", "approve", 212),
                       ("purchase_order@1", "issue_po", 6)])
    assert r == {"ship": False, "missing": [("issue_po", 6)]}

def t_budget_loader_bug_reproduced():
    b = debug_budget.load_v2(debug_budget.EXPORT)
    assert b[6] == 300

def t_budget_loader_fix_refuses():
    lq = {t: v * 3 // 4 for t, v in deploy_sim.TEAMS.items()}
    e = raises(lambda: debug_budget.load_fixed(debug_budget.EXPORT, lq),
               ValueError)
    assert "team 6" in str(e)

def t_budget_loader_fix_range():
    lq = {t: 1000 for t in range(1, 9)}
    good = debug_budget.EXPORT.replace("6,300,000", '6,"300,000"')
    raises(lambda: debug_budget.load_fixed(good, lq), ValueError)

def t_restart_asks_again():
    r = compare_designs.restart_design()
    assert r["extra_asks"] == r["issued"] and r["model"] == 212

if __name__ == "__main__":
    tests = [(k, v) for k, v in dict(globals()).items()
             if k.startswith("t_")]
    passed = 0
    for name, fn in tests:
        try: fn(); passed += 1; print(f"ok   {name[2:]}")
        except Exception as e: print(f"FAIL {name[2:]}: {e!r}")
    print(f"{passed}/{len(tests)} passed")
