# Tests for the production rename (5.5), the relative-import fix (5.6) and the scoped
# alternative (5.7). Run: python3 test_prod.py
import ast
import debug_relimport as dr
import incidents
import prod_rename as pr
from alt_scoped import scoped_replace, imports_module
from prod_index import ProdIndex
from prod_rename import prod_rename, taken
from relimport import resolve_from_fixed
from rename import verify

T, NEW = "shop.billing.tax.calc_total", "compute_total"
V = incidents.variants()

def green(now, out):
    v = verify(now, out)
    return not v["failing"] and v["contract_same"]

def t_reexport_followed():
    plan, now = V["I1 re-export through billing/__init__.py"]
    assert green(now, prod_rename(plan, now, T, NEW)[1])

def t_star_import_expanded():
    plan, now = V["I2 star import"]
    ix = ProdIndex(now)
    assert any(f == "shop/promo.py" for f, *_ in ix.refs[T])

def t_untyped_receiver_gets_alias_and_note():
    plan, now = V["I3 call through an object the index cannot type"]
    st, out, notes = prod_rename(plan, now, T, NEW)
    assert "calc_total = compute_total" in out["shop/billing/tax.py"]
    assert any("batch.py:9" in n for n in notes)

def t_taken_name_refused():
    plan, now = V["I4 new name already taken"]
    st, out, notes = prod_rename(plan, now, T, NEW)
    assert st.startswith("refused") and out == now
    assert taken(ProdIndex(now), T, NEW) == ["shop/billing/tax.py"]

def t_moved_branch_replanned():
    plan, now = V["I5 branch moved between plan and write"]
    st, out, notes = prod_rename(plan, now, T, NEW)
    assert notes[0].startswith("re-planned") and green(now, out)

def t_relative_import_resolution():
    n = lambda s: ast.parse(s).body[0]
    assert resolve_from_fixed("shop.billing.refunds", n("from .tax import x")) == "shop.billing.tax"
    assert resolve_from_fixed("a.b.c", n("from ..x import y")) == "a.x"
    assert resolve_from_fixed("a.b", n("from .x import y"), True) == "a.b.x"
    assert resolve_from_fixed("m", n("from os import path")) == "os"

def t_release_211_fixes_refunds():
    pr.ProdIndex = dr.FixedIndex
    try:
        f = dr.repo()
        assert green(f, prod_rename(f, f, T, NEW)[1])
    finally:
        pr.ProdIndex = ProdIndex

def t_release_21_misses_refunds():
    f = dr.repo()
    assert not green(f, prod_rename(f, f, T, NEW)[1])

def t_scoped_skips_strings():
    f = {"shop/billing/tax.py": "def calc_total(x):\n    return x\n",
         "shop/a.py": 'from shop.billing.tax import calc_total\nX = "calc_total"\n'}
    out = scoped_replace(f, T, NEW)
    assert 'X = "calc_total"' in out["shop/a.py"] and "import compute_total" in out["shop/a.py"]

def t_scoped_file_filter():
    assert imports_module("from shop.billing import tax", "shop.billing.tax")
    assert not imports_module("from shop.inventory import calc_total", "shop.billing.tax")

TESTS = [v for k, v in list(globals().items()) if k.startswith("t_")]
if __name__ == "__main__":
    bad = 0
    for t in TESTS:
        try:
            t(); print("ok  ", t.__name__[2:])
        except Exception as e:
            bad += 1; print("FAIL", t.__name__[2:], repr(e))
    print(f"{len(TESTS) - bad}/{len(TESTS)} passed")
    raise SystemExit(bad)
