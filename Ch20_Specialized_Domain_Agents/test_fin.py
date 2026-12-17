# Tests for Q2 to Q4: ledger, claims, verifier, guard. Run: python3 test_fin.py
from decimal import Decimal as D
from ledger import load_filing, calc, METRICS
from claims import extract
from verify import verify, Cite
from guard import apply, check

ROWS = [("revenue", "Q3_26", 412_600), ("revenue", "Q3_25", 380_000),
        ("revenue", "YTD_26", 1_190_000), ("cogs", "Q3_26", 250_000),
        ("operating_income", "Q3_26", 41_000), ("net_income", "Q3_26", 30_000)]
F = load_filing(ROWS, "thousands")
REV = Cite(D(412_600_000), "usd", "Q3_26", "revenue")

def raises(fn):
    try: fn()
    except ValueError: return True
    return False

TESTS = [
 ("scale applied once, in thousands", lambda: F["F1"].value == D(412_600_000)),
 ("unknown scale is refused", lambda: raises(lambda: load_filing(ROWS, "billions"))),
 ("float value is refused", lambda: raises(lambda: load_filing([("revenue", "Q3_26", 1.5)], "units"))),
 ("gross margin from the registry", lambda: round(calc(METRICS["gross_margin"][0], F)[0], 1) == D("39.4")),
 ("calc reports the facts it used", lambda: calc(METRICS["operating_margin"][0], F)[1] == ["F5", "F1"]),
 ("calc refuses a function call", lambda: raises(lambda: calc("__import__('os')", F))),
 ("calc refuses division by zero", lambda: raises(lambda: calc("revenue.Q3_26 / 0", F))),
 ("extract skips years and counts", lambda: extract("In 2026 we ran 14 stores.") == []),
 ("extract: $412.6 million, half step", lambda: (lambda c: c.value == D(412_600_000)
      and c.half_step == D(50_000))(extract("$412.6 million [F1]")[0])),
 ("verify passes a correct sentence", lambda: verify("Third-quarter revenue was $412.6 million [F1].", {"F1": REV}) == []),
 ("verify catches $412.6 billion", lambda: verify("Third-quarter revenue was $412.6 billion [F1].",
      {"F1": REV})[0][1] == "value"),
 ("verify catches a nine-month number", lambda: verify("Revenue for the nine months was $412.6 million [F1].",
      {"F1": REV})[0][1] == "period"),
 ("verify flags an uncited number", lambda: verify("Revenue was about $41 million.", {})[0][1] == "uncited"),
 ("guard blocks our rating", lambda: apply("Revenue rose. We rate the stock a Buy.")[0] == "Revenue rose."),
 ("guard keeps attributed guidance", lambda: check("Management expects revenue will grow.") == []),
 ("guard escalates non-public info", lambda: apply("This is non-public information.")[2] != []),
]
passed = 0
for i, (name, fn) in enumerate(TESTS, 1):
    try: ok = bool(fn())
    except Exception: ok = False
    passed += ok
    print(f"Fin        {i:02d} {name:44s} {'ok' if ok else 'FAIL'}")
print(f"{passed}/{len(TESTS)} passed")
