"""Scenario 03 debugging exercise: a seeded simulation of the numeric
verifier. v1.2 accepts any number that some tool returned in the session;
v1.3 accepts only slots filled for the claim's own entity, metric and
period, and sends any literal number back for a rewrite. Rates are [S]."""
import random

FACTS = {  # (entity, metric, period) -> value in $ millions
    ("RTLR", "revenue", "FY2025"): 1180.0, ("RTLR", "revenue", "Q4 FY2025"): 312.0,
    ("RTLR", "revenue", "Q4 FY2024"): 223.0, ("RTLR", "revenue", "FY2024"): 1052.0,
    ("PEER", "revenue", "FY2025"): 1415.0, ("PEER", "revenue", "Q4 FY2025"): 377.0}

def answer(rng):
    """A question about RTLR returns target, prior-period and peer facts; the
    model writes slots, but sometimes types a number into the prose."""
    claims = []
    for key in rng.sample([k for k in FACTS if k[0] == "RTLR"], 3):
        if rng.random() < 0.08:                      # writes a literal, not a slot [A]
            r = rng.random()
            if r < 0.6:   val = FACTS[key]                               # right
            elif r < 0.9: val = FACTS[rng.choice([k for k in FACTS if k != key])]  # copied
            else:         val = round(FACTS[key] * rng.uniform(1.05, 1.4))          # made up
            claims.append(("literal", key, val))
        else:
            claims.append(("slot", key, FACTS[key]))
    return claims

def verify_v12(claims):            # "is this number one the tools returned?"
    seen = set(FACTS.values())
    return [c for c in claims if c[2] not in seen]

def verify_v13(claims):            # slots only, each from its own key
    return [c for c in claims if c[0] == "literal" or FACTS[c[1]] != c[2]]

def day(rng, verify, n=1000):
    shown = wrong_shown = blocked = 0; trace = None
    for i in range(n):
        claims = answer(rng); bad = verify(claims)
        blocked += bool(bad)
        for kind, key, val in claims:
            if (kind, key, val) in bad: continue
            shown += 1
            if val != FACTS[key]:
                wrong_shown += 1
                if trace is None: trace = (f"A-{i:04d}", key, val)
    return shown, wrong_shown, blocked, trace

if __name__ == "__main__":
    for label, verify in (("v1.2", verify_v12), ("v1.3", verify_v13)):
        rng = random.Random(11)
        print(f"== verifier {label}, five days of 1,000 answers")
        for d in range(1, 6):
            shown, wrong, blocked, tr = day(rng, verify)
            print(f"day {d} claims_shown={shown} wrong_shown={wrong:2} ({100 * wrong / shown:.2f}%)"
                  f" answers_rewritten={blocked:3}")
            if tr and d == 1:
                k = tr[1]
                print(f"  trace {tr[0]} {k[0]} {k[1]} {k[2]}: text says {tr[2]:,.0f}, "
                      f"fact is {FACTS[k]:,.0f} -> PASSED")
