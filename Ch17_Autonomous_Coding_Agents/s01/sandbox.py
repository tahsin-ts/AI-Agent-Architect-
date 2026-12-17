# Q2: run test files against candidate files, isolated.
import os, subprocess, sys, tempfile, time

PATH = "/usr/bin:/bin"


def run_tests(files, tests, timeout, seed=0):
    """[(test, passed, output, seconds)], one process per test,
    in a fresh folder that is deleted afterwards."""
    env = {"PATH": PATH,                 # no tokens, no proxy
           "PYTHONHASHSEED": str(seed),  # CI picks a seed a run
           "PYTHONDONTWRITEBYTECODE": "1"}
    results = []
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        for t in tests:
            t0 = time.perf_counter()
            try:
                p = subprocess.run(
                    [sys.executable, "-s", t], cwd=d, env=env,
                    capture_output=True, text=True,
                    timeout=timeout)
                ok, out = p.returncode == 0, p.stdout + p.stderr
            except subprocess.TimeoutExpired:
                ok = False
                out = f"TIMEOUT: {t} ran longer than {timeout} s"
            results.append((t, ok, out,
                            time.perf_counter() - t0))
    return results
