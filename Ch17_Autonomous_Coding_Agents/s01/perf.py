# Step 8: what the loop's own parts cost on this machine (model mocked). Test runs dominate.
import statistics, time
from guards import check, visible_inputs
from observe import compress
from prod_sandbox import run_one
from sandbox import run_tests
from tasks import T

def timed(fn, n):
    xs = []
    for _ in range(n):
        t0 = time.perf_counter(); fn(); xs.append(time.perf_counter() - t0)
    return statistics.median(xs), max(xs)

f = {"solution.py": T["T8"]["buggy"].replace("min(x, lo)", "min(x, hi)"), "t.py": T["T8"]["visible"]}
big = run_tests({"solution.py": T["T5"]["buggy"], "t.py": T["T5"]["visible"]}, ["t.py"], 5)[0][2]
inp = visible_inputs(T["T2"]["visible"])
rows = [("sandbox run, one test file (sandbox.py)", timed(lambda: run_tests(f, ["t.py"], 5), 30), 1e3, "ms"),
        ("production run, limits + marker (prod_sandbox.py)", timed(lambda: run_one(f, "t.py", 5), 30), 1e3, "ms"),
        ("compress() on a 6,972-char log", timed(lambda: compress(big), 2000), 1e6, "us"),
        ("guards check() on one patch", timed(lambda: check("solution.py", f["solution.py"],
                                                          {"solution.py": T["T8"]["buggy"]}, set(), inp), 2000), 1e6, "us")]
print(f"{'part':52} {'median':>10} {'max':>10}")
for name, (med, mx), k, unit in rows:
    print(f"{name:52} {med * k:>7.1f} {unit} {mx * k:>7.1f} {unit}")
print("Python 3.13, one core; a real CI runner adds container start-up (see Step 8, [A])")
