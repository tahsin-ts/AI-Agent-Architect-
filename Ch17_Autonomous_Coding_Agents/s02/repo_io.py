# Read a repository into {path: text}, and run its checks in a scratch copy.
import os, re, subprocess, sys, tempfile
from pathlib import Path


def read_all(root):
    return {os.path.relpath(os.path.join(d, f), root): Path(d, f).read_text()
            for d, _, fs in os.walk(root) for f in sorted(fs)
            if f.endswith((".py", ".json")) and "__pycache__" not in d}


def materialize(files, d):
    for f, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(d, f)) or d, exist_ok=True)
        Path(d, f).write_text(text)


def run_checks(files, contract_cmd):
    """(compiles, tests_ran, failing [(kind, name)], contract output)."""
    with tempfile.TemporaryDirectory() as d:
        materialize(files, d)
        for f in files:
            if f.endswith(".py"):
                try:
                    compile(files[f], f, "exec")
                except SyntaxError:
                    return False, 0, [("COMPILE", f)], ""
        env = {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"}
        p = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                           cwd=d, capture_output=True, text=True, env=env, timeout=30)
        api = subprocess.run([sys.executable, "-B", "-c", contract_cmd], cwd=d,
                             capture_output=True, text=True, env=env, timeout=30)
    m = re.search(r"Ran (\d+)", p.stderr)
    bad = re.findall(r"^(FAIL|ERROR): (\w+)", p.stderr, re.M)
    return True, int(m.group(1)) if m else 0, bad, (api.stdout or api.stderr).strip()
