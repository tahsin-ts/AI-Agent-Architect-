# Step 5.6 debugging exercise. A payments service keeps billing helpers in a package that
# uses relative imports. Release 2.1's rename (prod_rename with the Q1 resolver) leaves
# `from .tax import calc_total` alone, the tests fail with ImportError, and the run is rolled
# back as "tests fail". The fix resolves relative imports; FixedIndex is release 2.1.1.
import ast
from incidents import base, test
from prod_index import ProdIndex
from prod_rename import prod_rename
import prod_rename as pr
from relimport import resolve_from_fixed
from rename import verify
from symindex import modname

T, NEW = "shop.billing.tax.calc_total", "compute_total"


class FixedIndex(ProdIndex):
    def __init__(self, files):
        self.pkgs = {modname(f) for f in files if f.endswith("__init__.py")}
        super().__init__(files)

    def resolve(self, mod, node):
        return resolve_from_fixed(mod, node, mod in self.pkgs)


def repo():
    f = base()
    f["shop/billing/refunds.py"] = ("from .tax import calc_total\n\n\ndef refund(paid, country):\n"
                                    "    return -calc_total(paid, country)\n")
    f["tests/test_refunds.py"] = test("refund", ("from shop.billing.refunds import refund",
                                                 "self.assertEqual(refund(100, 'BD'), -115.0)"))
    return f


def run(index_cls):
    pr.ProdIndex = index_cls
    files = repo()
    status, out, notes = prod_rename(files, files, T, NEW)
    ix = index_cls(files)
    refs = sorted({f for f, *_ in ix.refs[T]})
    return status, verify(files, out), refs, out


if __name__ == "__main__":
    node = ast.parse("from .tax import calc_total").body[0]
    print(f"from .tax import calc_total in shop.billing.refunds:")
    print(f"   release 2.1   resolves to: {ProdIndex.resolve('shop.billing.refunds', node)}")
    print(f"   release 2.1.1 resolves to: {resolve_from_fixed('shop.billing.refunds', node)}")
    for name, cls in (("release 2.1", ProdIndex), ("release 2.1.1", FixedIndex)):
        status, v, refs, out = run(cls)
        print(f"== {name}: {status}; tests {v['tests']}" +
              (f", failing {', '.join(v['failing'])}" if v["failing"] else "") +
              f"; contract {'same' if v['contract_same'] else 'CHANGED'}")
        print(f"   files the index links to {T}: {', '.join(refs)}")
        print(f"   refunds.py line 1 after the rename: {out['shop/billing/refunds.py'].splitlines()[0]}")
    pr.ProdIndex = ProdIndex
    for mod, src, pkg in [("a.b.c", "from .x import y", False), ("a.b.c", "from ..x import y", False),
                          ("a.b", "from .x import y", True), ("a.b.c", "from . import y", False)]:
        print(f"   {src:22} in {mod}{' (package)' if pkg else ''} -> "
              f"{resolve_from_fixed(mod, ast.parse(src).body[0], pkg)}")
