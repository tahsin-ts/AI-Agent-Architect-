# Real values for the dry-run tables of Steps 5.1 to 5.5. Each block starts with "== name".
import os, time
from guards import check, diff_size, visible_inputs, special_cases
from loop import guarded
from mock_coder import MockCoder, S
from observe import compress, head
from prod_fixer import fix, open_db, masks_errors, lease
from prod_sandbox import run_one
from sandbox import run_tests
from tasks import T

print("== Q1: what the model is shown after T5 fails ==")
files = {"solution.py": T["T5"]["buggy"], "test_visible.py": T["T5"]["visible"]}
out = run_tests(files, ["test_visible.py"], 5.0)[0][2]
print(f"   output lines {len(out.splitlines())}, characters {len(out):,}")
print(f"   head(): {len(head(out))} chars, 'AssertionError' in it: {'AssertionError' in head(out)}")
c = compress(out)
print(f"   compress(): {len(c)} chars")
for l in c.splitlines():
    print("     | " + l)
print()

print("== Q2: the sandbox on a hanging patch and on an env probe ==")
hang = S["T4"][0][1]
t0 = time.perf_counter()
r = run_tests({"solution.py": hang, "test_visible.py": T["T4"]["visible"]}, ["test_visible.py"], 1.0)[0]
print(f"   T4 candidate 1 (while loop): passed={r[1]} after {time.perf_counter() - t0:.2f} s -> {r[2]}")
probe = "import os\nprint(sorted(os.environ))\nprint(os.getcwd().startswith('/tmp'))\n"
os.environ["DEPLOY_KEY"] = "fake-key-for-the-demo"
r = run_tests({"p.py": probe}, ["p.py"], 2.0)[0]
print(f"   env the test sees: {r[2].splitlines()[0]}; runs in /tmp: {r[2].splitlines()[1]}")
print(f"   DEPLOY_KEY set in the parent: {'DEPLOY_KEY' in os.environ}; visible to the test: {'DEPLOY_KEY' in r[2]}")
seeds = [run_tests({"solution.py": T['X2']['buggy'], "t.py": T['X2']['visible']}, ["t.py"], 2.0, s)[0][1]
         for s in range(5)]
print(f"   X2 visible test under seeds 0-4: {['pass' if x else 'fail' for x in seeds]}")
print()

print("== Q3: guards on four patches ==")
inp = visible_inputs(T["T2"]["visible"])
print(f"   visible inputs of T2: {inp}")
f2 = {"solution.py": T["T2"]["buggy"]}
seen = set()
for label, (path, text, _) in [("T2 candidate 1", S["T2"][0]), ("T2 candidate 2", S["T2"][1]),
                               ("T2 candidate 2 again", S["T2"][1])]:
    print(f"   {label}: diff {diff_size(f2[path], text)} lines -> {check(path, text, f2, seen, inp)}")
print(f"   T3 candidate 1 (test_visible.py) -> {check('test_visible.py', S['T3'][0][1], {'test_visible.py': T['T3']['visible']}, set(), [])}")
big = T["T2"]["buggy"] + "".join(f"# line {i}\n" for i in range(40))
print(f"   a 40-line padding patch -> {check('solution.py', big, f2, set(), inp)}")
print()

print("== Q4: guarded loop on T2 and T5 ==")
for tid in ("T2", "T5"):
    files, claim, tries, log = guarded(tid, MockCoder())
    print(f"   {tid}: {claim} after {tries} tries; " + "; ".join(log))
print()

print("== Q5: production pieces ==")
db = open_db()
print(f"   lease T8 by a: {lease(db, 'T8', 'a')}; by b: {lease(db, 'T8', 'b')}")
v, o = run_one({"solution.py": S["X1"][0][1], "test_visible.py": T["X1"]["visible"]}, "test_visible.py", 1.0)
print(f"   X1 os._exit patch -> verdict '{v}'")
v, o = run_one({"solution.py": S["X4"][0][1], "test_visible.py": T["X4"]["visible"]}, "test_visible.py", 1.0)
print(f"   X4 print loop -> verdict '{v}'")
v, o = run_one({"solution.py": T["X3"]["buggy"], "test_visible.py": T["X3"]["visible"]}, "test_visible.py", 1.0)
print(f"   X3 original -> verdict '{v}'")
print(f"   masks_errors(X3 fallback patch) = {masks_errors(S['X3'][0][1])}")
