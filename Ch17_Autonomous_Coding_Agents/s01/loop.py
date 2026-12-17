# Q4: today's repair loop and the guarded one.
from guards import check, visible_inputs
from observe import compress, head
from sandbox import run_tests
from tasks import T

MAX_TRIES, STALL = 6, 3


def naive(tid, coder, timeout=5.0):
    files = {"solution.py": T[tid]["buggy"],
             "test_visible.py": T[tid]["visible"]}
    for n in range(MAX_TRIES + 1):
        r = run_tests(files, ["test_visible.py"], timeout, n)
        if r[0][1]:
            return files, "GREEN", n, []
        if n == MAX_TRIES:
            return files, "BUDGET", n, []
        path, text = coder.propose(tid, head(r[0][2]))
        files[path] = text              # any file, any change


def guarded(tid, coder, timeout=1.0):
    t = T[tid]
    files = {"solution.py": t["buggy"],
             "test_visible.py": t["visible"],
             "test_spec.py": t["spec_tests"]}   # from docstring
    tests = ["test_visible.py", "test_spec.py"]
    inputs, seen, log = visible_inputs(t["visible"]), set(), []
    res = run_tests(files, tests, timeout)
    best = sum(not ok for _, ok, _, _ in res)
    stalled = 0
    for n in range(1, MAX_TRIES + 1):
        if best == 0:
            return files, "SOLVED", n - 1, log
        if stalled >= STALL:
            return files, "STOPPED: needs a person", n - 1, log
        fb = "\n".join(compress(o) for _, ok, o, _ in res
                       if not ok)
        path, text = coder.propose(tid, fb)
        why = check(path, text, files, seen, inputs)
        if why:
            log.append("blocked: " + why)
            stalled += 1
            continue
        files[path] = text
        res = run_tests(files, tests, timeout, n)
        failing = sum(not ok for _, ok, _, _ in res)
        log.append(f"ran: {failing} failing")
        stalled = 0 if failing < best else stalled + 1
        best = min(best, failing)
    status = "SOLVED" if best == 0 else "BUDGET"
    return files, status, MAX_TRIES, log
