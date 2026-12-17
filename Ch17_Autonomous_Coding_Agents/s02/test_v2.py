# Tests for Q1-Q4 (index, navigation, rename, SQL). No model is called.
# Run: python3 test_v2.py
import ast
from navigate import callers, dyn_callers, reaches, repo_map
from rename import naive, symbol_rename, verify
from repo_io import read_all
from symindex import Index
import store

T, INV = "shop.billing.tax.calc_total", "shop.inventory.calc_total"
FILES = read_all("repo")
IX = Index(FILES)

def t_two_definitions_kept_apart():
    assert T in IX.defs and INV in IX.defs and IX.defs[T][0] != IX.defs[INV][0]

def t_module_alias_resolved():
    assert ("shop/checkout.py", 6, 23, "call", "shop.checkout.checkout") in IX.refs[T]

def t_import_alias_resolved():
    assert "shop.reports.daily" in callers(IX, T)

def t_other_module_not_mixed_in():
    assert callers(IX, INV) == ["shop.checkout.checkout"]

def t_dynamic_lookup_flagged():
    assert dyn_callers(IX, T) == ["shop.plugins.pricing_hook"]

def t_tests_found_through_callers():
    assert len([u for u in reaches(IX, T) if ".test_" in u]) == 6

def t_repo_map_fits_budget_and_ranks():
    m = repo_map(IX, T, 260)
    assert len(m) <= 260 and m.splitlines()[0].startswith("shop/billing/tax.py")

def t_naive_breaks_contract_and_hook():
    v = verify(FILES, naive(FILES, "calc_total", "compute_total"))
    assert not v["contract_same"] and "test_pricing_hook" in v["failing"]

def t_symbol_rename_green():
    out, review = symbol_rename(FILES, IX, T, "compute_total")
    v = verify(FILES, out)
    assert v["tests"] == "6/6" and v["contract_same"]
    assert out["shop/inventory.py"] == FILES["shop/inventory.py"]
    assert "shop/config.json:1" in review

def t_symbol_rename_keeps_local_alias():
    out, _ = symbol_rename(FILES, IX, T, "compute_total")
    assert "compute_total as gross" in out["shop/reports.py"]

def t_rename_output_parses():
    out, _ = symbol_rename(FILES, IX, T, "compute_total")
    for f, s in out.items():
        if f.endswith(".py"):
            ast.parse(s)

def t_sql_reach_matches_python():
    db = store.load(IX)
    q = open("queries.sql").read().split("\n\n")[2]
    got = {u for u, _ in db.execute(q)}
    assert got == reaches(IX, T)

def t_sql_rejects_bad_kind():
    db = store.load(IX)
    try:
        db.execute("INSERT INTO ref VALUES (?,?,?,?,?,?)", (T, "x", 1, 0, "write", None))
    except Exception as e:
        assert "CHECK" in str(e)
    else:
        raise AssertionError("bad kind accepted")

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
