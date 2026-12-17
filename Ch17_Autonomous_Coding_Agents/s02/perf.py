# Step 8: building the index on real code from the Python standard library.
import ast, os, statistics, sys, time
from navigate import callers, reaches
from prod_index import ProdIndex

LIB = os.path.dirname(os.__file__)


def package(name):
    root = os.path.join(LIB, name)
    out = {}
    for d, _, fs in os.walk(root):
        if "test" in d.split(os.sep) or "__pycache__" in d:
            continue
        for f in fs:
            if f.endswith(".py"):
                rel = os.path.relpath(os.path.join(d, f), LIB)
                out[rel] = open(os.path.join(d, f), encoding="utf-8").read()
    return out


print(f"{'package':10} {'files':>6} {'lines':>8} {'defs':>6} {'refs':>7} {'build ms':>9} {'us/line':>8}")
total_lines = total_s = 0
for name in ("json", "email", "http", "asyncio"):
    files = package(name)
    lines = sum(s.count("\n") for s in files.values())
    t0 = time.perf_counter()
    ix = ProdIndex(files)
    s = time.perf_counter() - t0
    total_lines += lines; total_s += s
    refs = sum(len(v) for v in ix.refs.values())
    print(f"{name:10} {len(files):>6} {lines:>8,} {len(ix.defs):>6} {refs:>7,} {s * 1000:>9.0f} {s / lines * 1e6:>8.1f}")
print(f"{'all four':10} {'':>6} {total_lines:>8,} {'':>6} {'':>7} {total_s * 1000:>9.0f} {total_s / total_lines * 1e6:>8.1f}")
files = package("email")
f = max(files, key=lambda k: len(files[k]))
xs = []
for _ in range(20):
    t0 = time.perf_counter(); ast.parse(files[f]); xs.append(time.perf_counter() - t0)
print(f"re-parse one changed file ({f}, {files[f].count(chr(10)):,} lines): {statistics.median(xs) * 1000:.1f} ms")
ix = ProdIndex(files)
target = max(ix.refs, key=lambda k: len(ix.refs[k]))
t0 = time.perf_counter(); r = reaches(ix, target); s = time.perf_counter() - t0
print(f"reaches() for the most-used symbol ({target}, {len(ix.refs[target])} refs): {len(r)} units in {s * 1000:.2f} ms")
print(f"Python {sys.version.split()[0]}, one core")
