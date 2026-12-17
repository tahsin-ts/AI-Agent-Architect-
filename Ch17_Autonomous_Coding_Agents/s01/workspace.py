# Step 5.6: how release 1.3 ran a test, and the 1.3.1 fix.
import os, subprocess, sys, tempfile

COMMIT_TS = 1765756800          # every file stamped with this
ENV = {"PATH": "/usr/bin:/bin"}


def _py(args, cwd):
    try:
        p = subprocess.run([sys.executable] + args, cwd=cwd,
                           env=ENV, capture_output=True,
                           text=True, timeout=1.0)
    except subprocess.TimeoutExpired:
        return False, ["TIMEOUT"]
    out = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode == 0, out[-1:]


def bug_run(files, test, ws):
    """Release 1.3: one folder per task, reused."""
    os.makedirs(ws, exist_ok=True)
    for name, text in files.items():
        p = os.path.join(ws, name)
        with open(p, "w") as f:
            f.write(text)
        os.utime(p, (COMMIT_TS, COMMIT_TS))   # same mtime
    return _py([test], ws)                    # writes .pyc


def fix_run(files, test, ws=None):
    """Release 1.3.1: fresh folder, no bytecode cache."""
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        return _py(["-B", test], d)
