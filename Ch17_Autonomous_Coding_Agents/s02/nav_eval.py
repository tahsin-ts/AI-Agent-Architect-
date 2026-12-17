# Five navigation questions answered by grep-style text search and by the symbol index,
# then the context each approach would give the model for the rename.
import re
from navigate import callers, reaches, repo_map, dyn_callers
from repo_io import read_all
from symindex import Index

TAX, INV = "shop.billing.tax.calc_total", "shop.inventory.calc_total"
files = {f: t for f, t in read_all("repo").items() if f.endswith(".py")}
ix = Index(read_all("repo"))
lines = {f: t.splitlines() for f, t in files.items()}

def grep(pattern):
    return [(f, i + 1, l) for f, ls in lines.items() for i, l in enumerate(ls) if re.search(pattern, l)]

def enclosing(f, line):
    for i in range(line - 2, -1, -1):
        m = re.match(r"\s*def (\w+)", lines[f][i])
        if m:
            return m.group(1)

short = lambda names: sorted(n.split(".")[-1] for n in names)
grep_callers = short(enclosing(f, n) for f, n, l in grep(r"calc_total\(") if not l.lstrip().startswith("def"))
called = {m for l in lines["shop/checkout.py"][4:] for m in re.findall(r"(\w+)\(", l)}
label = lambda d: f"{d.split('.')[-1]} ({d.split('.')[-2]})"
checkout_calls = sorted(label(fq) for fq, rs in ix.refs.items() for *_, k, u in rs
                        if k == "call" and u == "shop.checkout.checkout")
q = [("Where is billing's calc_total defined?", ["shop/billing/tax.py:3"],
      [f"{f}:{n}" for f, n, _ in grep(r"def calc_total\b")], [f"{ix.defs[TAX][0]}:{ix.defs[TAX][1]}"]),
     ("Who calls billing's calc_total?", ["checkout", "daily", "invoice_line"], grep_callers,
      short(callers(ix, TAX))),
     ("Who calls inventory's calc_total?", ["checkout"], grep_callers, short(callers(ix, INV))),
     ("What does checkout() call in the repo?", ["calc_total (inventory)", "calc_total (tax)"],
      sorted(label(d) for d in ix.defs if d.split(".")[-1] in called), checkout_calls),
     ("Which tests exercise billing's calc_total?",
      ["test_api_contract", "test_checkout", "test_daily", "test_invoice", "test_pricing_hook", "test_units"],
      short(enclosing(f, n) for f, n, _ in grep("calc_total") if f.startswith("tests")),
      short(r for r in reaches(ix, TAX) if ".test_" in r))]
score = {"grep": 0, "index": 0}
for i, (question, gold, g, x) in enumerate(q, 1):
    score["grep"] += g == gold; score["index"] += x == gold
    show = lambda a: ", ".join(a) or "(nothing)"
    print(f"Q{i} {question}\n   grep : {show(g)}  {'ok' if g == gold else 'WRONG'}"
          f"\n   index: {show(x)}  {'ok' if x == gold else 'WRONG'}")
print(f"correct: grep {score['grep']}/5, index {score['index']}/5")
for f, n, m, w in ix.dynamic:
    print(f"flagged: {f}:{n} looks up a name in {m} at run time (inside {w.split('.')[-1]})")
need = {"shop/billing/tax.py", "shop/billing/invoice.py", "shop/checkout.py", "shop/reports.py", "shop/plugins.py"}
top3 = sorted(files, key=lambda f: -files[f].count("calc_total"))[:3]
rmap = repo_map(ix, TAX, 260)
in_map = {r.split(":")[0] for r in rmap.splitlines()}
print(f"\ncontext for the rename, keyword top 3 files -> {len(need & set(top3))}/5 needed files")
print("   " + ", ".join(top3))
print(f"repo map, 260 characters, ranked from {TAX} -> {len(need & in_map)}/5 needed files")
print("\n".join("   " + r for r in rmap.splitlines()))
