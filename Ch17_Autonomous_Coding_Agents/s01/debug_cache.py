# Step 5.6 debugging exercise. Release 1.3 of the Fixer reused one workspace per task to save
# setup time, and set every file's modified time to the commit time so builds were reproducible.
# Python's bytecode cache checks a source file's mtime and size only, so a one-token fix of the
# same length (lo -> hi) kept running the old bytecode. bug_run() is release 1.3; fix_run() is 1.3.1.
import os, shutil, tempfile
from guards import check, visible_inputs
from mock_coder import MockCoder
from tasks import T

from workspace import bug_run, fix_run


def attempt(tid, runner):
    ws = tempfile.mkdtemp()
    t, coder, seen, log = T[tid], MockCoder(), set(), []
    files = {"solution.py": t["buggy"], "test_visible.py": t["visible"]}
    ok, last = runner(files, "test_visible.py", ws)
    log.append(f"run 0 (original)  {'pass' if ok else 'fail'}  {last[0] if last else ''}")
    stalled = 0
    for n in range(1, 7):
        if ok:
            break
        if stalled >= 3:
            log.append("STOPPED: needs a person")
            break
        path, text = coder.propose(tid, "\n".join(last))
        why = check(path, text, files, seen, visible_inputs(t["visible"]))
        if why:
            log.append(f"try {n}: blocked: {why}")
            stalled += 1
            continue
        files[path] = text
        ok, last = runner(files, "test_visible.py", ws)
        log.append(f"try {n}: patched {path} ({len(text)} bytes)  {'pass' if ok else 'fail'}  "
                   f"{last[0] if last else ''}")
        stalled = 0 if ok else stalled + 1
    pyc = [f for f in os.listdir(os.path.join(ws, "__pycache__"))] if os.path.isdir(os.path.join(ws, "__pycache__")) else []
    shutil.rmtree(ws)
    return ok, log, pyc


if __name__ == "__main__":
    print(f"buggy line: {T['T8']['buggy'].splitlines()[2].strip()}  ({len(T['T8']['buggy'])} bytes)")
    for name, runner in (("release 1.3 (bug_run)", bug_run), ("release 1.3.1 (fix_run)", fix_run)):
        ok, log, pyc = attempt("T8", runner)
        print(f"== {name}: {'SOLVED' if ok else 'not solved'}")
        for l in log:
            print("   " + l)
        if pyc:
            print(f"   cached bytecode left in workspace: {', '.join(pyc)}")
    from sim import WEIGHTS, N
    hit = [tid for tid in WEIGHTS if attempt(tid, fix_run)[0] and not attempt(tid, bug_run)[0]]
    share = sum(WEIGHTS[t] for t in hit)
    print(f"task shapes that 1.3.1 solves and 1.3 does not: {', '.join(hit)} -> {share:.0%} of the "
          f"weekly mix, about {share * N:.0f} of {N} tasks a week stopped although the fix was right")
