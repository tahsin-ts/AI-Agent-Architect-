# The five incidents from the first month of symbol-aware renames (Step 5.5), replayed on
# variants of the sample repository. Each variant is a service without the getattr plugin, so
# no run-time alias hides a missed edit. "before" is Step 5.3 (Index + symbol_rename);
# "after" is the production rename. Both are verified by compiling, running every test and
# comparing the public contract.
from repo_io import read_all
from rename import symbol_rename, verify
from prod_rename import prod_rename
from symindex import Index

T, NEW = "shop.billing.tax.calc_total", "compute_total"


def base():
    f = read_all("repo")
    for k in ("shop/plugins.py", "shop/config.json"):
        f.pop(k)
    t = f["tests/test_shop.py"].split("\n")
    f["tests/test_shop.py"] = "\n".join(l for l in t if "pricing_hook" not in l)
    return f


def test(name, body):
    return (f"import unittest\n{body[0]}\n\nclass T(unittest.TestCase):\n"
            f"    def test_{name}(self):\n        {body[1]}\n")


def variants():
    v = {}
    f = base()
    f["shop/billing/__init__.py"] = "from shop.billing.tax import calc_total\n"
    f["shop/quotes.py"] = ("from shop.billing import calc_total\n\n\ndef quote(subtotal, country):\n"
                           "    return calc_total(subtotal, country)\n")
    f["tests/test_quotes.py"] = test("quote", ("from shop.quotes import quote",
                                               "self.assertEqual(quote(100, 'BD'), 115.0)"))
    v["I1 re-export through billing/__init__.py"] = (f, f)
    f = base()
    f["shop/promo.py"] = ("from shop.billing.tax import *\n\n\ndef promo(subtotal, country):\n"
                          "    return calc_total(subtotal * 0.9, country)\n")
    f["tests/test_promo.py"] = test("promo", ("from shop.promo import promo",
                                              "self.assertEqual(promo(100, 'GB'), 108.0)"))
    v["I2 star import"] = (f, f)
    f = base()
    f["shop/batch.py"] = ("from shop.billing import tax\n\n\nclass Batch:\n    def __init__(self, engine=tax):\n"
                          "        self.engine = engine\n\n    def run(self, rows):\n"
                          "        return [self.engine.calc_total(s, c) for s, c in rows]\n")
    f["tests/test_batch.py"] = test("batch", ("from shop.batch import Batch",
                                              "self.assertEqual(Batch().run([(100, 'BD')]), [115.0])"))
    v["I3 call through an object the index cannot type"] = (f, f)
    f = base()
    f["shop/billing/tax.py"] += ('\n\ndef compute_total(lines):\n    """Legacy: sum of line amounts, '
                                 'no VAT."""\n    return sum(lines)\n')
    f["tests/test_legacy.py"] = test("legacy", ("from shop.billing.tax import compute_total",
                                                "self.assertEqual(compute_total([1, 2]), 3)"))
    v["I4 new name already taken"] = (f, f)
    plan = base()
    now = dict(plan)
    now["shop/reports.py"] = '"""Daily revenue report."""\n' + plan["shop/reports.py"]
    v["I5 branch moved between plan and write"] = (plan, now)
    return v


def show(v):
    return (f"compiles {'yes' if v['compiles'] else 'NO'}, tests {v['tests']}"
            + (f" (failing {', '.join(v['failing'])})" if v["failing"] else "")
            + f", contract {'same' if v['contract_same'] else 'CHANGED'}")


if __name__ == "__main__":
    for name, (plan, now) in variants().items():
        before, _ = symbol_rename(now, Index(plan), T, NEW)
        status, after, notes = prod_rename(plan, now, T, NEW)
        print(name)
        print(f"   before: {show(verify(now, before))}")
        print(f"   after:  {status}; {show(verify(now, after))}")
        for n in notes:
            print(f"           {n}")
