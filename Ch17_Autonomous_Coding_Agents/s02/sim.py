# Step 7: 200 rename requests on generated repositories. Each repository starts from a core
# (billing/tax.py with calc_total, an invoice module and its test) and adds each trap below with
# its probability [A]; every trap brings its own test. Three designs rename calc_total to
# compute_total; each result is really compiled, tested and contract-checked.
import json, random, time
import debug_relimport as dr
import prod_rename as pr
from alt_scoped import scoped_replace
from incidents import test
from prod_rename import prod_rename
from rename import naive, verify

T, NEW, N, SEED = "shop.billing.tax.calc_total", "compute_total", 200, 7
TRAPS = {"same name in another module": .30, "aliased import": .40, "public JSON field": .25,
         "run-time getattr": .10, "re-export": .20, "star import": .08, "relative import": .30,
         "call through an object": .10, "new name taken": .03, "branch moved": .05}
API = 'from shop.billing.invoice import invoice_total\n\n\ndef order_json(x):\n    return {"calc_total": invoice_total(x)}\n'


def gen(rng):
    traps = [t for t, p in TRAPS.items() if rng.random() < p]
    f = {"shop/__init__.py": "", "shop/billing/__init__.py": "", "tests/__init__.py": "",
         "shop/billing/tax.py": 'def calc_total(subtotal):\n    """Subtotal plus 15% VAT."""\n'
                                '    return round(subtotal * 1.15, 2)\n',
         "shop/billing/invoice.py": "from shop.billing.tax import calc_total\n\n\ndef invoice_total(x):\n"
                                    "    return calc_total(x)\n",
         "tests/test_invoice.py": test("invoice", ("from shop.billing.invoice import invoice_total",
                                                   "self.assertEqual(invoice_total(100), 115.0)")),
         "shop/api.py": "def order_json(x):\n    return {}\n"}
    if "same name in another module" in traps:
        f["shop/inventory.py"] = "def calc_total(cart):\n    return sum(cart)\n"
        f["shop/checkout.py"] = ("from shop.billing import tax\nfrom shop.inventory import calc_total as units\n\n\n"
                                 "def checkout(x, cart):\n    return tax.calc_total(x), units(cart)\n")
        f["tests/test_checkout.py"] = test("checkout", ("from shop.checkout import checkout",
                                                        "self.assertEqual(checkout(100, [1, 2]), (115.0, 3))"))
    if "aliased import" in traps:
        f["shop/reports.py"] = ("from shop.billing.tax import calc_total as gross\n\n\ndef daily(xs):\n"
                                "    return sum(gross(x) for x in xs)\n")
        f["tests/test_reports.py"] = test("daily", ("from shop.reports import daily",
                                                    "self.assertEqual(daily([100]), 115.0)"))
    if "public JSON field" in traps:
        f["shop/api.py"] = API
        f["tests/test_api.py"] = test("api", ("from shop.api import order_json",
                                              "self.assertEqual(set(order_json(1)), {'calc_total'})"))
    if "run-time getattr" in traps:
        f["shop/config.json"] = '{"hook": "calc_total"}'
        f["shop/plugins.py"] = ("import json, os\nfrom shop.billing import tax\n\n\ndef hook(x):\n"
                                "    p = os.path.join(os.path.dirname(__file__), 'config.json')\n"
                                "    name = json.load(open(p))['hook']\n    return getattr(tax, name)(x)\n")
        f["tests/test_plugins.py"] = test("hook", ("from shop.plugins import hook",
                                                   "self.assertEqual(hook(100), 115.0)"))
    if "re-export" in traps:
        f["shop/billing/__init__.py"] = "from shop.billing.tax import calc_total\n"
        f["shop/quotes.py"] = "from shop.billing import calc_total\n\n\ndef quote(x):\n    return calc_total(x)\n"
        f["tests/test_quotes.py"] = test("quote", ("from shop.quotes import quote",
                                                   "self.assertEqual(quote(100), 115.0)"))
    if "star import" in traps:
        f["shop/promo.py"] = "from shop.billing.tax import *\n\n\ndef promo(x):\n    return calc_total(x * 0.9)\n"
        f["tests/test_promo.py"] = test("promo", ("from shop.promo import promo",
                                                  "self.assertEqual(promo(100), 103.5)"))
    if "relative import" in traps:
        f["shop/billing/refunds.py"] = "from .tax import calc_total\n\n\ndef refund(x):\n    return -calc_total(x)\n"
        f["tests/test_refunds.py"] = test("refund", ("from shop.billing.refunds import refund",
                                                     "self.assertEqual(refund(100), -115.0)"))
    if "call through an object" in traps:
        f["shop/batch.py"] = ("from shop.billing import tax\n\n\nclass Batch:\n    def __init__(self, e=tax):\n"
                              "        self.e = e\n\n    def run(self, xs):\n        return [self.e.calc_total(x) for x in xs]\n")
        f["tests/test_batch.py"] = test("batch", ("from shop.batch import Batch",
                                                  "self.assertEqual(Batch().run([100]), [115.0])"))
    if "new name taken" in traps:
        f["shop/billing/tax.py"] += "\n\ndef compute_total(lines):\n    return sum(lines)\n"
        f["tests/test_legacy.py"] = test("legacy", ("from shop.billing.tax import compute_total",
                                                    "self.assertEqual(compute_total([1, 2]), 3)"))
    plan, now = f, dict(f)
    if "branch moved" in traps:
        now["shop/billing/invoice.py"] = '"""Invoices."""\n' + f["shop/billing/invoice.py"]
    return traps, plan, now


def outcome(now, after, status=None):
    if status and status.startswith("refused"):
        return "refused, asked a person"
    v = verify(now, after)
    other = after.get("shop/inventory.py") != now.get("shop/inventory.py")
    if v["failing"] or not v["compiles"]:
        return "CI red, PR wasted"
    tests_changed = any(after[f] != now[f] for f in now if f.startswith("tests/"))
    if not v["contract_same"] or other or tests_changed:
        return "shipped a break"
    return "correct"


def run(seed=SEED, n=N):
    pr.ProdIndex = dr.FixedIndex
    rng, rows = random.Random(seed), []
    for i in range(n):
        traps, plan, now = gen(rng)
        if verify(now, now)["failing"]:
            raise RuntimeError(f"repo {i} is red before any rename: {traps}")
        st, b, notes = prod_rename(plan, now, T, NEW)
        rows.append({"repo": i + 1, "traps": traps, "files": len(now),
                     "naive": outcome(now, naive(now, "calc_total", NEW)),
                     "scoped": outcome(now, scoped_replace(now, T, NEW)),
                     "production": outcome(now, b, st),
                     "notes": len([x for x in notes if x.startswith("check by hand")])})
    return rows


if __name__ == "__main__":
    t0 = time.perf_counter()
    rows = run()
    json.dump(rows, open("out/sim_rows.json", "w"), indent=0)
    print(f"{len(rows)} repositories, {sum(r['files'] for r in rows) / len(rows):.1f} files each on average, "
          f"{time.perf_counter() - t0:.0f} s")
    for d in ("naive", "scoped", "production"):
        c = {}
        for r in rows:
            c[r[d]] = c.get(r[d], 0) + 1
        print(f"  {d:10} " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
