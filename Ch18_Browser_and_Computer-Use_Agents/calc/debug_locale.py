# Scenario 03 debugging exercise. After the accounting VM was rebuilt with a German regional setting, Ledger 7's
# open-invoice export wrote amounts as 1.234,50 and the import step parsed them with float() after dropping
# commas. Exact-reference matches still matched; amount-based tiers fell apart.
import csv, io, random

def export(rows, locale):
    out = io.StringIO(); w = csv.writer(out, delimiter=";")
    for ref, amt in rows:
        s = f"{amt:,.2f}"
        if locale == "de": s = s.replace(",", "X").replace(".", ",").replace("X", ".")
        w.writerow([ref, s])
    return out.getvalue()

def parse_v1(s):            # release 1.2: drop thousands commas, float()
    return float(s.replace(",", ""))

def parse_v2(s, decimal):   # release 1.2.1: the decimal mark comes from the export's header row
    t = s.replace("." if decimal == "," else ",", "")
    return float(t.replace(",", ".")) if decimal == "," else float(t)

if __name__ == "__main__":
    rng = random.Random(3)
    rows = [(f"INV-{40100 + i}", round(rng.uniform(80, 9000), 2)) for i in range(400)]
    text = export(rows, "de")
    print("first export lines:", " | ".join(text.splitlines()[:3]))
    for name, fn in (("release 1.2  parse", parse_v1), ("release 1.2.1 parse", lambda s: parse_v2(s, ","))):
        got, bad, crash = [], 0, 0
        for (ref, amt), line in zip(rows, csv.reader(io.StringIO(text), delimiter=";")):
            try:
                v = fn(line[1]); bad += abs(v - amt) > 0.005; got.append(v)
            except ValueError:
                crash += 1
        print(f"{name}: {400 - bad - crash}/400 amounts right, {bad} wrong, {crash} unreadable; "
              f"e.g. {rows[0][1]:.2f} read as {got[0] if got else '-'}")
