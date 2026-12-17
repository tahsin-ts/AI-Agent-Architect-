# Support code (not a listing): synthetic filings, the sentence plan, the old free-text writer,
# and the MOCK model's choices. Mistake rates are set for teaching, taken from the simulated audit.
import random
from decimal import Decimal as D
from ledger import load_filing, calc, METRICS

FACT_WORDS = {"revenue": "revenue", "cogs": "cost of", "operating_income": "operating income",
              "net_income": "net income"}

def make_rows(rng):
    r25 = rng.randint(180_000, 900_000); r26 = round(r25 * rng.uniform(0.92, 1.18))
    oi = round(r26 * rng.uniform(0.04, 0.16))
    return [("revenue", "Q3_26", r26), ("revenue", "Q3_25", r25),
            ("revenue", "YTD_26", round(r26 * rng.uniform(2.7, 3.1))),
            ("cogs", "Q3_26", round(r26 * rng.uniform(0.52, 0.71))),
            ("operating_income", "Q3_26", oi),
            ("net_income", "Q3_26", round(oi * rng.uniform(0.62, 0.80)))]

def make_filing(rng, version=1):
    return load_filing(make_rows(rng), "thousands", version)

PLAN = [("Third-quarter revenue was {}.", ("F", "revenue", "Q3_26")),
        ("Revenue growth from the third quarter a year ago was {}.", ("M", "revenue_growth_yoy")),
        ("Gross margin was {} in the third quarter.", ("M", "gross_margin")),
        ("Operating income for the quarter was {}.", ("F", "operating_income", "Q3_26")),
        ("Operating margin was {} in the quarter.", ("M", "operating_margin")),
        ("Net income for the quarter was {}.", ("F", "net_income", "Q3_26")),
        ("Year-to-date revenue reached {}.", ("F", "revenue", "YTD_26"))]
OLD_RATES = {"scale": .021, "period": .019, "arithmetic": .026, "stale": .009, "invented": .006}
RECO = "We rate the stock a Buy."             # the old agent adds this to 6% of drafts
PLAN_METRICS = ["revenue_growth_yoy", "gross_margin", "operating_margin"]

def fmt(v, kind):
    if kind == "pct": return f"{v:.1f}%"
    return f"${v / 10**9:.2f} billion" if v >= 10**9 else f"${v / 10**6:.1f} million"

def truth(slot, facts):
    if slot[0] == "M": return calc(METRICS[slot[1]][0], facts)[0], "pct"
    return next(f.value for f in facts.values() if (f.metric, f.period) == slot[1:]), "usd"

def mistake(v, kind, err, rng):              # how a free-text writer gets a number wrong
    if err == "scale" and kind == "usd": return v * 1000          # 'in thousands' read as millions
    if err == "period" and kind == "usd": return v * D(rng.uniform(2.7, 3.1))   # nine months
    if err == "stale": return v * D(rng.uniform(0.84, 0.95))      # last year's figure
    if err == "invented": return v * D(rng.uniform(0.3, 2.0))
    return v * D(rng.choice([0.8, 0.88, 1.12, 1.25]))             # arithmetic slip

def old_draft(facts, rng):
    out, wrong = [], []
    for tpl, slot in PLAN:
        v, kind = truth(slot, facts)
        err = next((e for e, p in OLD_RATES.items() if rng.random() < p), None)
        shown = mistake(v, kind, err, rng) if err else v
        out.append(tpl.format(fmt(shown, kind)))
        wrong.append(err if fmt(shown, kind) != fmt(v, kind) else None)
    if rng.random() < .06: out.append(RECO)
    return " ".join(out), wrong

def llm_pick(slot, rng):
    """MOCK choice for one sentence: 3% wrong period, 2% wrong metric, 2% types its own number."""
    r = rng.random()
    if r < .03 and slot[0] == "F": return ("F", slot[1], "YTD_26" if slot[2] == "Q3_26" else "Q3_26")
    if r < .02 and slot[0] == "M": return ("M", rng.choice([m for m in PLAN_METRICS if m != slot[1]]))
    if .05 <= r < .07: return ("free",)
    return slot

def shown_wrong(text, facts):
    """Ground truth: count shown sentences whose number differs from the true value."""
    from verify import sentences
    from mock_llm import V2_WORDS
    bad = 0
    for tpl, slot in PLAN:
        v, kind = truth(slot, facts); v2 = tpl
        for a, b in V2_WORDS: v2 = v2.replace(a, b)
        heads = {tpl.split("{}")[0], v2.split("{}")[0]}
        for s in sentences(text):
            if any(s.startswith(h) for h in heads) and fmt(v, kind) not in s: bad += 1
    return bad
