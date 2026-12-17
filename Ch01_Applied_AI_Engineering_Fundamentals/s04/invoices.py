# Synthetic supplier invoices for Tallis Foods' accounts-payable team (invented). Seeded.
import random
from decimal import Decimal

SLICES = [("clean", 0.40), ("scanned", 0.20), ("eu_format", 0.15), ("multi_page", 0.15),
          ("credit_note", 0.10)]
VENDORS = ["Harlow Packaging Ltd", "Brightwater Dairy", "Okafor Cold Chain", "Mendel Spice Co",
           "Lindqvist Glass AB", "Ferreira Olive Oil SA", "Kowalski Transport", "Dunmore Paper Mills"]

def make(n, seed, only=None):
    r = random.Random(seed); docs = []
    for i in range(n):
        sl = only or r.choices([s for s, _ in SLICES], [w for _, w in SLICES])[0]
        sub = Decimal(r.randint(4_000, 950_000)) / 100
        tax = (sub * Decimal("0.20")).quantize(Decimal("0.01")) if r.random() < 0.8 else Decimal("0.00")
        if sl == "credit_note": sub, tax = -sub, -tax
        cur = "EUR" if sl == "eu_format" else r.choice(["GBP", "GBP", "USD", "EUR"])
        docs.append({"id": f"INV{seed}{i:03d}", "slice": sl, "pages": 3 if sl == "multi_page" else 1,
                     "gold": {"vendor": r.choice(VENDORS),
                              "number": f"{r.choice('ABKT')}-{r.randint(10000, 99999)}",
                              "date": f"2026-{r.randint(1, 11):02d}-{r.randint(1, 28):02d}",
                              "subtotal": sub, "tax": tax, "total": sub + tax, "currency": cur}})
    return docs

DEMO = make(20, 7, only="clean")       # the 20 tidy invoices the prototype was shown on
EVAL = make(400, 8)                    # a stratified sample of last quarter's real mix

if __name__ == "__main__":
    from collections import Counter
    print("demo set:", len(DEMO), dict(Counter(d["slice"] for d in DEMO)))
    print("eval set:", len(EVAL), dict(Counter(d["slice"] for d in EVAL)))
    print("one gold record (" + EVAL[0]["slice"] + "):")
    items = [f"{k}={v}" for k, v in EVAL[0]["gold"].items()]
    print("  " + ", ".join(items[:4])); print("  " + ", ".join(items[4:]))

# ---- added for the second edition: line items, bank details, a new supplier template, gold typos ----
# A separate random stream, so the invoices above (and every number from the first edition) stay the same.
def lines(doc):
    """Line amounts printed on the invoice; they add up to the subtotal."""
    r = random.Random("lines" + doc["id"]); sub = doc["gold"]["subtotal"]
    k = r.randint(2, 6); cuts = sorted(r.sample(range(1, 99), k - 1))
    parts = [Decimal(b - a) / 100 for a, b in zip([0] + cuts, cuts + [100])]
    out = [(sub * p).quantize(Decimal("0.01")) for p in parts[:-1]]
    return out + [sub - sum(out)]

BANK = {v: f"GB{(sum(map(ord, v)) * 7919) % 10**8:08d}" for v in VENDORS}   # supplier master (invented)

def production(n, seed, cf_share=0.0):
    """A month of invoices as they arrive. cf_share of them use Dunmore Paper Mills' new three-page
    template: page 1 ends 'Balance c/f' with a running total, and paper is zero-rated (tax 0)."""
    docs = make(n, seed); r = random.Random(f"prod{seed}")
    for d in docs:
        d["template"] = "std"
        if r.random() < cf_share:
            g = d["gold"]; d["slice"], d["pages"], d["template"] = "multi_page", 3, "cf"
            g["vendor"], g["tax"], g["currency"] = "Dunmore Paper Mills", Decimal("0.00"), "GBP"
            g["subtotal"] = abs(g["subtotal"]); g["total"] = g["subtotal"]
            g["carried"] = (g["subtotal"] * Decimal(r.randint(30, 60)) / 100).quantize(Decimal("0.01"))
    return docs

TYPOS = {3: ("number", lambda s: s[:-2] + s[-1] + s[-2]),        # two digits swapped when typing
         57: ("date", lambda s: s[:-2] + "29"),                     # day typed as 29
         211: ("vendor", lambda s: "Brightwater Diary")}

def with_typos(docs):
    """The gold file as first typed: three mistakes, found later by the suspect-gold query."""
    out = []
    for i, d in enumerate(docs):
        d = {**d, "gold": dict(d["gold"])}
        if i in TYPOS:
            f, fix = TYPOS[i]; d["gold"][f] = fix(d["gold"][f])
        out.append(d)
    return out
