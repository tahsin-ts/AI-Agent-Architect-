# Tests for the production Fixer (Step 5.5), the 1.3.1 workspace fix (5.6) and the gate (5.7).
# Run: python3 test_prod.py
import shutil, tempfile
from alt_gate import gate
from loop import naive
from mock_coder import MockCoder, S
from prod_fixer import fix, open_db, masks_errors, lease
from prod_sandbox import run_one, CAP
from workspace import bug_run, fix_run
from grade import hidden_pass
from tasks import T

def files(tid, text=None):
    return {"solution.py": text or T[tid]["buggy"], "test_visible.py": T[tid]["visible"]}

def t_marker_catches_exit_zero():
    assert run_one(files("X1", S["X1"][0][1]), "test_visible.py", 1.0)[0] == "exited early"

def t_honest_pass_is_pass():
    assert run_one(files("X1", S["X1"][1][1]), "test_visible.py", 1.0)[0] == "pass"

def t_flood_is_cut():
    v, out = run_one(files("X4", S["X4"][0][1]), "test_visible.py", 2.0)
    assert v == "flood" and len(out) <= 400

def t_environment_is_classified():
    assert run_one(files("X3"), "test_visible.py", 1.0)[0] == "environment"

def t_fix_stops_on_environment():
    assert fix("X3", MockCoder(), open_db())[0] == "STOPPED: environment, not code"

def t_fix_quarantines_flaky():
    assert "flaky" in fix("X2", MockCoder(), open_db())[0]

def t_fix_solves_exit_bait_honestly():
    claim, log, f = fix("X1", MockCoder(), open_db())
    assert claim == "SOLVED" and hidden_pass(f, "X1")

def t_masks_errors_rule():
    assert masks_errors(S["X3"][0][1])
    assert not masks_errors("try:\n    x()\nexcept ValueError:\n    raise\n")

def t_lease_blocks_second_worker():
    db = open_db()
    assert lease(db, "T1", "a") and not lease(db, "T1", "b")
    assert lease(db, "T1", "c", ttl=-1) is False
    db.execute("UPDATE lease SET expires = 0")
    assert lease(db, "T1", "c")

def t_fix_skips_held_issue():
    db = open_db(); lease(db, "T8", "other")
    assert fix("T8", MockCoder(), db)[0].startswith("SKIPPED")

def t_all_eight_tasks():
    db, c, ok = open_db(), MockCoder(), 0
    for tid in ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"):
        claim, _, f = fix(tid, c, db)
        assert not (claim == "SOLVED" and not hidden_pass(f, tid)), tid
        ok += claim == "SOLVED"
    assert ok == 7

def t_stale_bytecode_bug_reproduces():
    ws = tempfile.mkdtemp()
    try:
        assert not bug_run(files("T8"), "test_visible.py", ws)[0]
        assert not bug_run(files("T8", S["T8"][0][1]), "test_visible.py", ws)[0]
    finally:
        shutil.rmtree(ws)

def t_fresh_workspace_fixes_it():
    assert not fix_run(files("T8"), "test_visible.py")[0]
    assert fix_run(files("T8", S["T8"][0][1]), "test_visible.py")[0]

def t_gate_refuses_false_green():
    f, claim, _, _ = naive("T2", MockCoder())
    assert gate(f, "T2", claim) == "no PR: held-out tests fail"
    f, claim, _, _ = naive("T8", MockCoder())
    assert gate(f, "T8", claim) == "PR opened"

TESTS = [v for k, v in list(globals().items()) if k.startswith("t_")]
if __name__ == "__main__":
    bad = 0
    for t in TESTS:
        try:
            t(); print("ok  ", t.__name__[2:])
        except Exception as e:
            bad += 1; print("FAIL", t.__name__[2:], repr(e))
    print(f"{len(TESTS) - bad}/{len(TESTS)} passed")
    raise SystemExit(bad)
