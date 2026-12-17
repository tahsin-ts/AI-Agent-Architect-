"""Scenario 02 debugging exercise: a seeded simulation of the grounding
check across six weeks. The vendor's transcript changes in week 4; a hotfix
ships in week 5; v2.5 is the real fix. Every rate printed here is [S]."""
import random, re

WORDS = {"five": 5, "ten": 10, "twelve": 12, "twenty": 20, "twenty five": 25,
         "fifty": 50, "seventy five": 75, "one hundred": 100}
DRUGS = {"metoprolol": 50, "lisinopril": 10, "atorvastatin": 20,
         "metformin": 500, "amlodipine": 5, "sertraline": 100}

def digits(text):
    return set(re.findall(r"\d+", text))

def digits_and_words(text):
    found = digits(text)
    for w, v in sorted(WORDS.items(), key=lambda kv: -len(kv[0])):
        if re.search(r"\b" + w + r"\b", text):
            found.add(str(v)); text = text.replace(w, " ")
    return found

def check_v23(claim, span):            # numbers in the claim must be in the span
    return digits(claim) <= digits(span)

def check_v24(claim, span):            # hotfix after the week-4 spike
    if not digits(span):
        return True                    # "nothing to compare" -> skip the rule
    return digits(claim) <= digits(span)

def check_v25(claim, span):            # real fix: read number words; no number said -> block
    said = digits_and_words(span)
    return bool(digits(claim)) is False or (bool(said) and digits(claim) <= said)

def spoken(drug, dose, week):
    if week >= 4:                      # vendor transcript v3.1 writes numbers as words
        dose = next((w for w, v in WORDS.items() if v == dose), str(dose))
    return f"{drug} {dose} milligrams"

def week_of_notes(rng, week, n=2000):
    for i in range(n):
        for _ in range(rng.randint(1, 4)):
            drug = rng.choice(sorted(DRUGS)); dose = DRUGS[drug]
            claim = f"Continue {drug} {dose} mg."
            if rng.random() < 0.03:    # the dose was never said in the room
                span = f"keep going with the {drug}"
                invented = rng.random() < 0.5
                if not invented: claim = f"Continue {drug}, dose [not stated]."
                yield f"N{week}-{i:04d}", claim, span, invented
            else:
                yield f"N{week}-{i:04d}", claim, spoken(drug, dose, week), False

def run(check_for_week, label, weeks, seed=4):
    rng = random.Random(seed); out = []
    for week in range(1, 7):
        check = check_for_week(week)
        n = blocked = leaked = invented = 0
        trace = None
        for note, claim, span, inv in week_of_notes(rng, week):
            ok = check(claim, span); n += 1; invented += inv
            blocked += (not ok) and not inv
            leaked += ok and inv
            if inv and ok and trace is None: trace = (note, claim, span)
        if week in weeks:
            out.append((week, check.__name__, n, blocked, invented, leaked, trace))
    print(f"== {label}")
    for w, name, n, b, inv, leak, tr in out:
        print(f"week {w} {name} sentences={n} false_blocks={b:4} ({100 * b / n:4.1f}%) "
              f"invented={inv} passed={leak:2}")
        if tr and w == 5:
            print(f"  trace {tr[0]} claim='{tr[1]}'\n        span='{tr[2]}' -> PASS")

if __name__ == "__main__":
    as_shipped = lambda w: check_v23 if w <= 4 else check_v24
    run(as_shipped, "as shipped (v2.3, hotfix v2.4 from week 5)", range(1, 7))
    run(lambda w: check_v25, "v2.5 on the same six weeks", range(1, 7))
    for claim, span in [("Continue metoprolol 50 mg.", "keep going with the metoprolol"),
                        ("Continue metoprolol 50 mg.", "metoprolol fifty milligrams"),
                        ("Continue metoprolol 25 mg.", "metoprolol fifty milligrams")]:
        print(f"'{claim}' vs '{span}': v2.4 {check_v24(claim, span)}, v2.5 {check_v25(claim, span)}")
