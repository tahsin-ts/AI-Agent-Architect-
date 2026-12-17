# Step 5.7: the scoped token replace against the symbol-aware rename, on the sample repo and
# on the five incident variants plus the relative-import repo.
import debug_relimport as dr
import incidents
from alt_scoped import scoped_replace
from prod_rename import prod_rename
import prod_rename as pr
from repo_io import read_all
from rename import verify

T, NEW = "shop.billing.tax.calc_total", "compute_total"
pr.ProdIndex = dr.FixedIndex                      # release 2.1.1
cases = {"sample repo (with getattr plugin)": (read_all("repo"),) * 2}
cases.update(incidents.variants())
cases["relative import (Step 5.6)"] = (dr.repo(),) * 2
score = {"scoped": 0, "production": 0}
for name, (plan, now) in cases.items():
    a = scoped_replace(now, T, NEW)
    st, b, _ = prod_rename(plan, now, T, NEW)
    va, vb = verify(now, a), verify(now, b)
    good = lambda v: not v["failing"] and v["contract_same"] and v["compiles"]
    score["scoped"] += good(va); score["production"] += good(vb)
    changed = lambda x: sum(now[f] != x[f] for f in now)
    print(name)
    print(f"   scoped:     {changed(a)} files, tests {va['tests']}, contract "
          f"{'same' if va['contract_same'] else 'CHANGED'}" + (f", failing {', '.join(va['failing'])}" if va['failing'] else ""))
    print(f"   production: {st}, {changed(b)} files, tests {vb['tests']}, contract "
          f"{'same' if vb['contract_same'] else 'CHANGED'}" + (f", failing {', '.join(vb['failing'])}" if vb['failing'] else ""))
print(f"left the repo green with the contract unchanged: scoped {score['scoped']}/{len(cases)}, "
      f"production {score['production']}/{len(cases)}")
