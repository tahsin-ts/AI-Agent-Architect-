# Real values for the dry-run tables of Steps 5.1 to 5.5. Each block starts with "== name".
import ast
from navigate import callers, dyn_callers, reaches, repo_map
from prod_index import ProdIndex
from prod_rename import prod_rename, taken
from rename import symbol_rename
from repo_io import read_all
from symindex import Index
import incidents

T = "shop.billing.tax.calc_total"
files = read_all("repo")
ix = Index(files)

print("== Q1: names in shop/checkout.py and shop/reports.py ==")
print(f"   definitions named calc_total: {[k for k in ix.defs if k.endswith('.calc_total')]}")
for r in ix.refs[T]:
    print(f"   ref {r}")
names = {f: dict(Index(files).scope(f, ix.trees[f])) for f in ('shop/checkout.py', 'shop/reports.py')}
for f, n in names.items():
    print(f'   {f}: {n}')
print()

print("== Q2: callers, lookups, reach ==")
print(f"   callers: {callers(ix, T)}")
print(f"   run-time lookups: {dyn_callers(ix, T)}")
r = reaches(ix, T)
print(f"   reaches: {len(r)} units, of them tests: {len([u for u in r if '.test_' in u])}")
print(f"   repo map at 260 chars has {len(repo_map(ix, T, 260).splitlines())} rows")
print()

print("== Q3: symbol rename spots ==")
spots = sorted({(f, l, c) for f, l, c, *_ in ix.refs[T]})
for f, l, c in spots:
    s = files[f].split("\n")[l - 1]
    print(f"   {f}:{l} col {c}: {s.strip()[:60]!r} -> text at col: {s[c:c + 10]!r}")
out, review = symbol_rename(files, ix, T, "compute_total")
print(f"   alias added to tax.py: {'calc_total = compute_total' in out['shop/billing/tax.py']}; review: {review}")
print()

print("== Q5: production rename on the incident variants ==")
v = incidents.variants()
plan, now = v["I1 re-export through billing/__init__.py"]
p = ProdIndex(now)
print(f"   I1 alias chain: shop.billing.calc_total -> {p.real('shop.billing.calc_total')}")
plan, now = v["I2 star import"]
p = ProdIndex(now)
print(f"   I2 promo.py names from the star: {sorted(k for k in p.scope('shop/promo.py', p.trees['shop/promo.py']) if k == 'calc_total')}")
plan, now = v["I3 call through an object the index cannot type"]
p = ProdIndex(now)
print(f"   I3 unresolved .calc_total: {[u for u in p.unresolved if u[2] == 'calc_total']}")
plan, now = v["I4 new name already taken"]
print(f"   I4 taken(): {taken(ProdIndex(now), T, 'compute_total')}")
plan, now = v["I5 branch moved between plan and write"]
st, o, notes = prod_rename(plan, now, T, "compute_total")
print(f"   I5 {st}: {notes[0]}")
