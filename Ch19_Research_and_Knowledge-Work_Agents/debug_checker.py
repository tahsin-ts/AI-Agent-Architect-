"""Scenario 03, Step 4.5: after the July style-card change, editors
found contradictions again, but the checker passed every section.
Plants 150 wrong numbers in 3 written forms and measures what the
digit-only checker (v1) and the normalising checker (v2) catch."""
import random, re

LEDGER = {"F2": 14.0, "F1": 3.2e9, "F7": 18.0, "F10": 410.0}
WORDS = {"eleven": 11, "twelve": 12, "fourteen": 14, "sixteen": 16,
         "eighteen": 18, "twenty": 20}
UNIT = {"bn": 1e9, "billion": 1e9, "m": 1e6, "million": 1e6}

def numbers_v1(text):
    """v1: digits only, as written ("3.2" from "3.2bn")."""
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]

NUM = re.compile(r"(\d+(?:\.\d+)?|" + "|".join(WORDS) + r")"
                 r"\s*(bn|billion|m\b|million)?", re.I)

def numbers_v2(text):
    """v2: words and units become values before the check."""
    out = []
    for n, u in NUM.findall(text.replace(",", "")):
        v = WORDS.get(n.lower(), None)
        v = float(n) if v is None else float(v)
        out.append(v * UNIT.get((u or "").lower(), 1))
    return out

def check_v1(text, fact):
    """v1: every digit string must equal the ledger value as shown;
    a sentence with no digits passes."""
    shown = f"{LEDGER[fact] / 1e9:g}" if LEDGER[fact] >= 1e9 \
        else f"{LEDGER[fact]:g}"
    return all(f"{v:g}" == shown for v in numbers_v1(text))

def check_v2(text, fact):
    """v2: words and units are read as values; the sentence must
    state the ledger value and nothing else."""
    vals = numbers_v2(text)
    return bool(vals) and all(abs(v - LEDGER[fact]) < 1e-6
                              for v in vals)

FORMS = [("digits", "F2", "The market grew {} per cent.",
          ["11", "12", "16", "20"]),
         ("word", "F2", "The market grew {} per cent.",
          ["eleven", "twelve", "sixteen", "twenty"]),
         ("unit", "F1", "Revenue reached ${} last year.",
          ["3.2 million", "3.2m", "3.2 million in sales"])]

if __name__ == "__main__":
    rng = random.Random(53)
    print("-- July 9 logs, report AT-3381, section 3 --")
    s = "The market grew eleven per cent, below last year."
    print(f"check section=3 numbers_found={numbers_v1(s)} "
          "ledger_refs=['F2'] result=PASS")
    print(f"editor note: section 3 says eleven per cent, summary "
          f"says 14% (F2)")
    print("-- 150 planted wrong numbers, 50 per form --")
    print(f"{'form':8s} {'one example':40s} {'v1 caught':>9s} "
          f"{'v2 caught':>9s}")
    for form, fact, tpl, bads in FORMS:
        c1 = c2 = 0
        for _ in range(50):
            text = tpl.format(rng.choice(bads))
            c1 += not check_v1(text, fact)
            c2 += not check_v2(text, fact)
        print(f"{form:8s} {tpl.format(bads[0]):40s} {c1:>6}/50 "
              f"{c2:>6}/50")
    good = ["The market grew 14 per cent.",
            "The market grew fourteen per cent.",
            "Revenue reached $3.2bn last year."]
    facts = ["F2", "F2", "F1"]
    for name, fn in (("v1", check_v1), ("v2", check_v2)):
        fp = sum(not fn(t, f) for t, f in zip(good, facts))
        print(f"{name} false alarms on 3 correct sentences: {fp}")
