# Scenario 4 numbers: the self-healing suite that passed a broken
# checkout. [A] assumed, [D] derived, [S] simulated with a fixed seed.
import random

# --- 1. the heal that went wrong, replayed on the redesigned page -----
OLD = {"role": "button", "name": "Place order", "cls": "btn-primary",
       "pos": (1, 0)}                     # (row, column) in the footer
NEW_PAGE = [
    {"role": "button", "name": "Continue shopping", "cls": "btn-primary",
     "pos": (1, 0)},
    {"role": "button", "name": "Complete purchase", "cls": "btn-cta",
     "pos": (1, 1)},
    {"role": "link", "name": "Edit cart", "cls": "link", "pos": (0, 0)}]


def similarity(old, el):
    """What the shipped healer scored: class, position, role."""
    return (2 * (el["cls"] == old["cls"]) + 2 * (el["pos"] == old["pos"])
            + (el["role"] == old["role"]))


INTENT = {"place order", "complete purchase", "buy now", "pay now"}


def intent_match(old, el):
    """Rebuilt healer: role must match and the accessible name must
    carry the same intent; ties are not healed, they go to review."""
    return el["role"] == old["role"] and el["name"].lower() in INTENT


def replay():
    print("Heal replay on the redesigned checkout")
    for el in NEW_PAGE:
        print(f"  {el['name']:18s} similarity {similarity(OLD, el)}"
              f"   intent match {intent_match(OLD, el)}")
    best = max(NEW_PAGE, key=lambda e: similarity(OLD, e))
    pick = [e for e in NEW_PAGE if intent_match(OLD, e)]
    print(f"  shipped healer picks: {best['name']}")
    name = pick[0]["name"] if len(pick) == 1 else "send to review"
    print(f"  rebuilt healer picks: {name}")


# --- 2. a year of deploys under three healing policies -------------
DEPLOYS, TESTS = 240, 240                      # [A] per year, suite
SEL_CHANGES = 3.0                              # [A] mean per deploy
BUG_P, COVER = 0.15, 0.85                      # [A] bug per deploy, cover
TARGET_BUG = 0.5          # [A] share of bugs that change the target itself
FIX_MIN = 20                                   # [A] fix a broken selector
POLICIES = {
    # wrong-heal rate, outcome asserted?, heals reviewed by a person?
    "no healing": (None, False, False),
    "heal by similarity (shipped)": (0.12, False, False),
    "heal by role+name, assert outcome": (0.03, True, True)}


def poisson(r, lam):
    k, p, L = 0, 1.0, pow(2.718281828, -lam)
    while True:
        p *= r.random()
        if p <= L:
            return k
        k += 1


def year(policy, seed=88, deploys=DEPLOYS):
    wrong_p, outcome, reviewed = POLICIES[policy]
    r, rb = random.Random(seed), random.Random(seed + 1)   # two streams
    s = dict(false_fail=0, eng_min=0, wrong_heal=0, bugs=0, escaped=0)
    for _ in range(deploys):
        for _ in range(poisson(r, SEL_CHANGES)):
            if wrong_p is None:
                s["false_fail"] += 1; s["eng_min"] += FIX_MIN
            elif r.random() < wrong_p:
                s["wrong_heal"] += 1
                if outcome:                    # outcome check fails loud
                    s["eng_min"] += FIX_MIN
            if reviewed:
                s["eng_min"] += 2              # [A] glance at each heal
        if rb.random() < BUG_P:
            s["bugs"] += 1
            covered = rb.random() < COVER
            on_target = rb.random() < TARGET_BUG
            masked = wrong_p is not None and not outcome and on_target
            if not covered or masked:
                s["escaped"] += 1
    return s


def table_policies():
    print(f"\nOne year: {DEPLOYS} deploys, {TESTS} E2E tests [S]")
    print(f"{'policy':36s}{'false fail':>11s}{'eng min':>8s}"
          f"{'bad heal':>9s}{'bugs':>5s}{'escaped':>8s}")
    for p in POLICIES:
        s = year(p)
        print(f"{p:36s}{s['false_fail']:>11}{s['eng_min']:>8}"
              f"{s['wrong_heal']:>9}{s['bugs']:>5}{s['escaped']:>8}")


# --- 3. visual regression: pixel diff vs masked perceptual diff --------
def visual(n=1000, seed=7):
    r = random.Random(seed)
    rows = {"pixel diff > 0.1%": [0, 0, 0],
            "masked + perceptual > 2%": [0, 0, 0]}
    for _ in range(n):
        bug = r.random() < 0.03                # [A] real visual bugs
        noise = abs(r.gauss(0.08, 0.05))       # [A] anti-aliasing, %
        dynamic = r.random() < 0.35            # [A] carousel, prices
        pixel = noise + (r.uniform(0.5, 4) if dynamic else 0)
        percept = noise * 0.3
        if bug:
            hit = r.uniform(1.5, 12)           # [A] size of the bug, %
            pixel += hit; percept += hit
        for name, val, thr in [("pixel diff > 0.1%", pixel, 0.1),
                               ("masked + perceptual > 2%", percept, 2)]:
            flag = val > thr
            rows[name][0] += flag and not bug
            rows[name][1] += bug and not flag
            rows[name][2] += bug and flag
    print(f"\nVisual checks on {n} screenshot pairs, 3% with a real bug [S]")
    print(f"{'rule':28s}{'false alarms':>13s}{'missed':>8s}{'caught':>8s}")
    for name, (fa, miss, hit) in rows.items():
        print(f"{name:28s}{fa:>13}{miss:>8}{hit:>8}")


# --- 4. the triage agent on failing runs -------------------------------
def triage(n=400, seed=11):
    r = random.Random(seed)
    kinds = [("flaky timing", .40), ("selector drift", .35),
             ("real bug", .25)]                # [A] share of failures
    acc = {"error text only": .62, "trace + DOM diff + network": .91}
    print(f"\nTriage of {n} failing runs [S]")
    for name, a in acc.items():
        right = bugs_missed = 0
        for _ in range(n):
            k = r.choices([k for k, _ in kinds],
                          [w for _, w in kinds])[0]
            ok = r.random() < a
            right += ok
            bugs_missed += (k == "real bug" and not ok)
        print(f"  {name:28s} right {right / n:5.1%}   real bugs "
              f"filed as noise {bugs_missed}")


def scale():
    print("\nScaling: deploys a year, no healing against the rebuilt"
          " healer [S]")
    print(f"{'scale':6s}{'deploys':>8s}{'none: eng h':>12s}{'escaped':>8s}"
          f"{'rebuilt: eng h':>15s}{'bad heal':>9s}{'escaped':>8s}")
    for k in (1, 3, 10):
        a = year("no healing", deploys=DEPLOYS * k)
        b = year("heal by role+name, assert outcome", deploys=DEPLOYS * k)
        print(f"{k:>3d}x  {DEPLOYS * k:>8,d}{a['eng_min'] / 60:>12.0f}"
              f"{a['escaped']:>8}{b['eng_min'] / 60:>15.0f}"
              f"{b['wrong_heal']:>9}{b['escaped']:>8}")


if __name__ == "__main__":
    replay(); table_policies(); visual(); triage(); scale()
