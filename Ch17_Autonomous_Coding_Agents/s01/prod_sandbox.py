# Q5 (part 1): the sandbox the production Fixer uses.
import os, resource, subprocess, sys, tempfile, uuid

CAP = 64 * 1024                  # bytes of test output kept
ENV_ERRORS = ("KeyError: 'FX_", "ConnectionRefusedError",
              "ModuleNotFoundError", "Name or service not known")


def _limits():
    resource.setrlimit(resource.RLIMIT_FSIZE, (CAP, CAP))
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20,) * 2)


def run_one(files, test, timeout, seed=0):
    """(verdict, output). Pass needs exit 0 AND the marker."""
    mark = uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        with open(os.path.join(d, test), "a") as f:
            f.write(f"\nprint({mark!r})\n")
        log = os.path.join(d, "run.log")
        env = {"PATH": "/usr/bin:/bin",
               "PYTHONHASHSEED": str(seed)}
        with open(log, "w") as out:
            try:
                p = subprocess.run(
                    [sys.executable, "-B", "-s", test],
                    cwd=d, env=env, stdout=out,
                    stderr=subprocess.STDOUT,
                    timeout=timeout, preexec_fn=_limits)
                rc = p.returncode
            except subprocess.TimeoutExpired:
                rc = "timeout"
        text = open(log, errors="replace").read()
    if rc == "timeout":
        return "timeout", text[-400:]
    if len(text) >= CAP:
        return "flood", text[-400:]
    if rc == 0 and mark in text:
        return "pass", text
    if rc == 0:
        return "exited early", text
    if any(e in text for e in ENV_ERRORS):
        return "environment", text
    return "fail", text
