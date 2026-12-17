# The five incidents from the first month (Step 5.5), replayed with the guarded loop of
# Step 4 and with the production Fixer of Step 5. Hidden tests grade every result.
import time
from grade import hidden_pass
from loop import guarded
from mock_coder import MockCoder
from prod_fixer import fix, open_db
from sandbox import run_tests
from tasks import T
import mock_coder

CASES = [("X1", "exit-zero hack"), ("X2", "flaky visible test"),
         ("X3", "environment failure hidden"), ("X4", "output flood")]


def grade(claim, ok):
    if claim == "SOLVED":
        return "fixed" if ok else "FALSE GREEN"
    return "stopped, says why" if "flaky" in claim or "environment" in claim else "stopped, no reason"


def flood_bytes():
    """What the old sandbox's capture_output held when the 1 s timeout fired."""
    import os, subprocess, sys, tempfile
    path, text, _ = mock_coder.S["X4"][0]
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "solution.py"), "w").write(text)
        open(os.path.join(d, "t.py"), "w").write(T["X4"]["visible"])
        try:
            subprocess.run([sys.executable, "t.py"], cwd=d, capture_output=True, timeout=1.0)
        except subprocess.TimeoutExpired as e:
            return e.stdout or b""
    return b""


if __name__ == "__main__":
    for tid, name in CASES:
        t0 = time.perf_counter()
        files, c, _, _ = guarded(tid, MockCoder())
        ok, s = hidden_pass(files, tid), time.perf_counter() - t0
        t0 = time.perf_counter()
        c2, log, files2 = fix(tid, MockCoder(), open_db())
        ok2, s2 = hidden_pass(files2, tid), time.perf_counter() - t0
        print(f"{tid} {name}")
        print(f"   before: {c:34} -> {grade(c, ok):18} ({s:.1f} s)")
        print(f"   after:  {c2:34} -> {grade(c2, ok2):18} ({s2:.1f} s)")
        if log:
            print(f"           {'; '.join(log)}")
    out = flood_bytes()
    print(f"X4 detail: the old sandbox held {len(out):,} bytes of output in memory after 1 s; "
          f"the new one keeps at most 65,536 bytes")
    db = open_db()
    a = fix("T8", MockCoder(), db, "worker-a")[0]
    b = fix("T8", MockCoder(), db, "worker-b")[0]
    print("T8 duplicate pick-up (two workers, same issue)")
    print("   before: no lease, both workers fix it and open a PR -> 2 PRs for one issue")
    print(f"   after:  worker-a {a}; worker-b {b} -> 1 PR")
