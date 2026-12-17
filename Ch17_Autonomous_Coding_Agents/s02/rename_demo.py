# Runs both renames on the sample repository and prints what each changed and how it verifies.
import difflib, os
from repo_io import read_all
from rename import naive, symbol_rename, verify
from symindex import Index

T = "shop.billing.tax.calc_total"
files = read_all("repo")
ix = Index(files)
for name, after, review in [("naive", naive(files, "calc_total", "compute_total"), None),
                            ("symbol-aware", *symbol_rename(files, ix, T, "compute_total"))]:
    changed = sorted(f for f in files if files[f] != after[f])
    v = verify(files, after)
    print(f"{name}: {len(changed)} files changed: {', '.join(changed)}")
    print(f"   compiles: {'yes' if v['compiles'] else 'NO'}   tests: {v['tests']} pass" +
          (f"   failing: {', '.join(v['failing'])}" if v["failing"] else ""))
    print(f"   contract: {v['contract']}  {'same' if v['contract_same'] else 'CHANGED'}")
    if "shop/inventory.py" in changed:
        print("   also edited shop/inventory.py, a different function")
    if review:
        print(f"   left for a person (the name inside a string): {', '.join(review)}")
new, _ = symbol_rename(files, ix, T, "compute_total")
print("\ndiff of the symbol-aware change:")
for f in sorted(files):
    for l in difflib.unified_diff(files[f].splitlines(), new[f].splitlines(), f, f, n=0, lineterm=""):
        if not l.startswith(("---", "@@")):
            print("  " + l)
