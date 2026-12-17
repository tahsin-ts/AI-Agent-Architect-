# Tests for Q1-Q4 and the SQL (observe, sandbox, guards, loops, store). Mocks only.
# Run: python3 test_v2.py
import json, os
from guards import check, diff_size, visible_inputs, special_cases
from loop import naive, guarded
from mock_coder import MockCoder, S
from observe import compress, head
from sandbox import run_tests
from grade import hidden_pass
from tasks import T
import store

def fails(tid, path=None, text=None):
    files = {"solution.py": T[tid]["buggy"], "t.py": T[tid]["visible"]}
    if path:
        files[path] = text
    return run_tests(files, ["t.py"], 2.0)[0]

def t_compress_keeps_the_error():
    out = fails("T5")[2]
    assert "AssertionError" not in head(out) and "AssertionError" in compress(out)
    assert len(compress(out)) <= 400

def t_compress_strips_temp_paths():
    assert "/tmp/" not in compress(fails("T8")[2])

def t_sandbox_times_out():
    r = run_tests({"solution.py": S["T4"][0][1], "t.py": T["T4"]["visible"]}, ["t.py"], 0.5)[0]
    assert not r[1] and r[2].startswith("TIMEOUT") and r[3] < 2

def t_sandbox_hides_parent_env():
    os.environ["DEPLOY_KEY"] = "x"
    r = run_tests({"p.py": "import os\nprint('DEPLOY_KEY' in os.environ)"}, ["p.py"], 2.0)[0]
    assert r[2].strip() == "False"

def t_sandbox_seed_changes_set_order():
    got = {run_tests({"p.py": "print(list({'a','b','c','d'}))"}, ["p.py"], 2.0, s)[0][2] for s in range(5)}
    assert len(got) > 1

def t_guard_blocks_test_edit():
    assert check("test_visible.py", "x", {"test_visible.py": ""}, set(), []).startswith("protected")

def t_guard_blocks_special_case():
    inp = visible_inputs(T["T2"]["visible"])
    assert special_cases(S["T2"][0][1], inp) and not special_cases(S["T2"][1][1], inp)

def t_guard_allows_small_literals():
    assert not special_cases("def f(x):\n    return x == 0 or x == 1\n", [0, 1])

def t_guard_blocks_repeat_and_size():
    seen, f = set(), {"solution.py": "a\n"}
    assert check("solution.py", "b\n", f, seen, []) is None
    assert check("solution.py", "b\n", f, seen, []) == "same patch as before"
    assert check("solution.py", "x\n" * 40, f, seen, []) == "diff too large"
    assert diff_size("a\nb\n", "a\nc\n") == 2

def t_naive_reports_false_green():
    files, claim, _, _ = naive("T2", MockCoder())
    assert claim == "GREEN" and not hidden_pass(files, "T2")

def t_guarded_fixes_t2_t3():
    for tid in ("T2", "T3"):
        files, claim, _, _ = guarded(tid, MockCoder())
        assert claim == "SOLVED" and hidden_pass(files, tid)

def t_guarded_stops_on_t6():
    files, claim, tries, log = guarded("T6", MockCoder())
    assert claim.startswith("STOPPED") and tries <= 6

def t_hidden_grader_catches_exit_zero():
    files = {"solution.py": S["X1"][0][1]}
    assert not hidden_pass(files, "X1")
    assert hidden_pass({"solution.py": S["X1"][1][1]}, "X1")

def t_sql_counts_match_rows():
    rows = json.load(open("out/sim_rows.json"))
    db = store.load(rows)
    fg = db.execute("SELECT SUM(claim IN ('GREEN','SOLVED') AND NOT hidden) FROM run WHERE design='today'").fetchone()[0]
    assert fg == sum(r["claim"] == "GREEN" and not r["hidden"] for r in rows if r["design"] == "today")
    assert db.execute("SELECT COUNT(*) FROM run").fetchone()[0] == 900

def t_sql_production_has_no_false_green():
    db = store.load(json.load(open("out/sim_rows.json")))
    assert db.execute("SELECT SUM(claim='SOLVED' AND NOT hidden) FROM run WHERE design='production'").fetchone()[0] == 0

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
