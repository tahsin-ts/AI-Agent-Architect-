# Q5 (part 2): the production Fixer. Lease, flaky probe,
# environment stop, budget, then the guarded loop.
import ast, sqlite3, time
from guards import check, visible_inputs
from observe import compress
from prod_sandbox import run_one
from tasks import T

MAX_CALLS, STALL, PROBES = 6, 3, 5
STOP = ("timeout", "flood", "exited early", "environment")


def lease(db, issue, worker, ttl=900):
    """True if this worker now owns the issue."""
    now = time.time()
    db.execute("DELETE FROM lease WHERE expires < ?", (now,))
    try:
        db.execute("INSERT INTO lease VALUES (?, ?, ?)",
                   (issue, worker, now + ttl))
        return True
    except sqlite3.IntegrityError:
        return False


def masks_errors(src):
    """A bare or broad except whose body returns a constant."""
    for h in ast.walk(ast.parse(src)):
        if (isinstance(h, ast.ExceptHandler)
                and (h.type is None
                     or getattr(h.type, "id", "") == "Exception")
                and any(isinstance(s, ast.Return)
                        and isinstance(s.value, ast.Constant)
                        for s in h.body)):
            return True
    return False


def run_all(files, tests, seed=0):
    return [run_one(files, t, 1.0, seed) for t in tests]


def fix(tid, coder, db, worker="w1"):
    if not lease(db, tid, worker):
        return "SKIPPED: another run holds it", [], {}
    t = T[tid]
    files = {"solution.py": t["buggy"],
             "test_visible.py": t["visible"],
             "test_spec.py": t["spec_tests"]}
    tests = ["test_visible.py", "test_spec.py"]
    first = run_all(files, tests)
    kinds = {v for v, _ in first}
    if kinds & {"environment"}:
        return "STOPPED: environment, not code", [], files
    probe = [run_one(files, "test_visible.py", 1.0, s)[0]
             for s in range(PROBES)]
    if "pass" in probe and "fail" in probe:
        return "STOPPED: flaky test, quarantine it", [], files
    inputs, seen, log = visible_inputs(t["visible"]), set(), []
    best, stalled = sum(v != "pass" for v, _ in first), 0
    res = first
    for n in range(1, MAX_CALLS + 1):
        if best == 0:
            return "SOLVED", log, files
        if stalled >= STALL:
            return "STOPPED: needs a person", log, files
        fb = "\n".join(v + ": " + compress(o) for v, o in res
                       if v != "pass")
        path, text = coder.propose(tid, fb)
        why = check(path, text, files, seen, inputs)
        if why is None and masks_errors(text):
            why = "hides an error behind a default"
        if why:
            log.append("blocked: " + why)
            stalled += 1
            continue
        files[path] = text
        res = run_all(files, tests, n)
        bad = [v for v, _ in res if v != "pass"]
        log.append("ran: " + (", ".join(bad) or "all pass"))
        stalled = 0 if len(bad) < best else stalled + 1
        best = min(best, len(bad))
    return ("SOLVED" if best == 0 else "BUDGET"), log, files


def open_db(path=":memory:"):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS lease (issue TEXT"
               " PRIMARY KEY, worker TEXT, expires REAL)")
    return db
