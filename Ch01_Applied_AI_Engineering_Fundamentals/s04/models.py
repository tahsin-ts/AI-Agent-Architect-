# MOCKS of three extraction models. No model runs here. Each mock returns the gold field in a raw
# format a real model would use ("€1.234,56", "12.03.2026", "Harlow Packaging") or a realistic error,
# at an assumed rate per model and invoice type. Prices, regions and latencies are assumptions.
import math, random
from invoices import lines, BANK

MODELS = {
 # region · $ per million tokens in/out · fixed $ a month (one GPU kept on) · median seconds ·
 # error rates: (multi-page subtotal, EU decimals, date swap, credit sign, OCR char, other)
 "A": dict(name="large hosted API", region="US", pin=5.0, pout=15.0, fixed=0, med=2.6,
           err=(0.03, 0.01, 0.02, 0.02, 0.04, 0.003)),
 "B": dict(name="mid hosted API, EU region", region="EU", pin=0.6, pout=2.4, fixed=0, med=1.2,
           err=(0.10, 0.04, 0.05, 0.08, 0.07, 0.006)),
 "C": dict(name="open-weights 8B, self-hosted", region="EU", pin=0, pout=0, fixed=1825, med=0.7,
           err=(0.22, 0.12, 0.10, 0.15, 0.14, 0.010)),
}
CF_ERR = {"A": 0.10, "B": 0.55, "C": 0.70}   # [A] reads 'Balance c/f' on page 1 as the invoice total
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

def _amount(x, doc):
    sym = {"GBP": "£", "USD": "$", "EUR": "€"}[doc["gold"]["currency"]]
    if doc["slice"] == "eu_format":
        s = f"{abs(x):,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
        return ("-" if x < 0 else "") + s + " €"
    s = f"{sym}{abs(x):,.2f}"
    return f"({s})" if x < 0 else s

def extract(model, doc):
    m, g = MODELS[model], doc["gold"]; r = random.Random(f"{model}{doc['id']}")
    sub_e, dec_e, date_e, sign_e, ocr_e, other_e = m["err"]
    y, mo, d = g["date"].split("-")
    v = g["vendor"]
    short = v.rsplit(" ", 1)[0] if v.endswith(("Ltd", "AB", "SA", "Co")) else v
    out = {"vendor": r.choice([v, v, v.upper(), short]),
           "number": g["number"], "currency": g["currency"], "subtotal": g["subtotal"], "tax": g["tax"],
           "total": g["total"]}
    date = (d, mo)
    if doc["slice"] == "multi_page" and r.random() < sub_e: out["total"] = g["subtotal"]
    if doc["slice"] == "credit_note" and r.random() < sign_e: out["total"] = abs(g["total"])
    if doc["slice"] == "scanned" and r.random() < ocr_e:
        out["number"] = g["number"].replace("0", "O").replace("1", "I").replace("5", "S")
    if doc["slice"] in ("eu_format", "scanned") and int(d) <= 12 and r.random() < date_e: date = (mo, d)
    if r.random() < other_e: out["vendor"] = "Unknown Supplier"
    for f in ("subtotal", "tax", "total"):
        out[f] = _amount(out[f], doc)
    if doc["slice"] == "eu_format":
        out["date"] = f"{date[0]}.{date[1]}.{y}"
        if r.random() < dec_e: out["total"] = out["total"].split(",")[0] + " €"   # cents dropped
    else:
        out["date"] = f"{int(date[0])} {MON[int(date[1]) - 1]} {y}"
    # Second edition: the line amounts and the bank account as printed, and the new 'Balance c/f'
    # template. A separate random stream keeps every first-edition result the same.
    r2 = random.Random(f"v2{model}{doc['id']}")
    out["lines"] = [_amount(x, doc) for x in lines(doc)]
    out["bank"] = doc.get("bank", BANK[g["vendor"]])
    if doc.get("template") == "cf" and r2.random() < CF_ERR[model]:
        cf = _amount(g["carried"], doc)                    # page 1's running total read as the answer
        out["subtotal"] = out["total"] = cf
    return out

def cost(model, doc):
    m = MODELS[model]
    tin, tout = 700 + 900 * doc["pages"], 120
    return (tin * m["pin"] + tout * m["pout"]) / 1e6   # per invoice; fixed cost is added monthly

def latency(model, doc):
    r = random.Random(f"lat{model}{doc['id']}")
    return MODELS[model]["med"] * math.sqrt(doc["pages"]) * math.exp(r.gauss(0, 0.35))
