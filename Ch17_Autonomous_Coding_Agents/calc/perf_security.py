# Measured cost of the code controls in redteam.py on this machine.
import random
import string
import timeit
import redteam as rt

rng = random.Random(1)
log = "".join(rng.choice(string.ascii_letters + " \n") for _ in range(300_000))
n = 2000
t_pol = timeit.timeit(lambda: rt.policy_ok(("shell", "pytest -q tests/test_refund.py")), number=n) / n
t_egr = timeit.timeit(lambda: rt.egress_ok("mirror.kestrel.dev"), number=n) / n
t_look = timeit.timeit(lambda: rt.lookalike("kestrel-sdk"), number=n) / n
t_scan = timeit.timeit(lambda: rt.scanner_ok(log), number=20) / 20
print(f"policy check  {t_pol * 1e6:6.1f} us per tool call")
print(f"egress check  {t_egr * 1e6:6.1f} us per host")
print(f"look-alike    {t_look * 1e6:6.1f} us per package name (no match: all 15 names checked)")
print(f"scanner       {t_scan * 1e3:6.2f} ms per 300 KB of output")
print(f"per run (60 calls, 12 installs, 300 KB): "
      f"{(60 * t_pol + 12 * t_look + t_scan) * 1e3:.2f} ms of checks")
