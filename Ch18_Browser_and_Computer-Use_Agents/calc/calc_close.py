# Scenario 03: month-end close on Ledger 7 (an invented 2009 desktop app). Plan arithmetic and a
# matching run on 6,000 synthetic payments. No app or model runs; numbers are [A] assumed,
# [S] from the synthetic run, [D] derived.
import random

PAYMENTS = 6000                                  # [A] a month's payments
# --- 1. three ways to drive the app: actions and time per run
SEC = {"vision click": 4.0, "UIA call": 0.25, "file import": 0.0}     # [A] seconds per action
PLANS = {
    "pilot: vision clicks per payment": {"vision click": 3 * PAYMENTS},
    "UIA per payment":                 {"UIA call": 3 * PAYMENTS},
    "file import + UIA for exceptions": {"file import": 1, "UIA call": 0, "vision click": 0},
}

def matcher(rng):
    """Match payments to invoices in tiers; return counts per tier."""
    tiers = {"exact reference": 0, "amount + date +-3 days": 0, "amount + customer": 0, "to a person": 0}
    for _ in range(PAYMENTS):
        r = rng.random()                          # [A] how clean the bank lines are
        if r < 0.82: tiers["exact reference"] += 1
        elif r < 0.93: tiers["amount + date +-3 days"] += 1
        elif r < 0.97: tiers["amount + customer"] += 1
        else: tiers["to a person"] += 1
    return tiers

if __name__ == "__main__":
    tiers = matcher(random.Random(7))
    exceptions = tiers["to a person"] + tiers["amount + customer"]
    PLANS["file import + UIA for exceptions"]["UIA call"] = 4 * exceptions // 3 + 40    # [D] reopen+post
    PLANS["file import + UIA for exceptions"]["vision click"] = 12                      # [A] 2 dialogs only
    print("1. Matching 6,000 synthetic payments [S]")
    for k, v in tiers.items(): print(f"   {k:<26}{v:>6}  {100 * v / PAYMENTS:5.1f}%")
    print(f"   exceptions posted by the agent through UIA: {exceptions} [D]")
    print("2. Actions and time per run")
    print(f"   {'plan':<36}{'actions':>8}{'minutes':>9}{'hours':>7}")
    for name, acts in PLANS.items():
        n = sum(acts.values()); s = sum(SEC[k] * v for k, v in acts.items())
        s += 300 if "file" in name else 0         # [A] export, import and check the file: 5 min
        print(f"   {name:<36}{n:>8}{s / 60:>9.0f}{s / 3600:>7.1f}")
    print("3. Wrong-click exposure: 1 in 2,000 vision clicks lands wrong [A]")
    for name, acts in PLANS.items():
        print(f"   {name:<36} expected wrong clicks per run {acts.get('vision click', 0) / 2000:5.2f}")
    print("4. Sensitivity: UIA plan minutes as UIA call time changes")
    for t in (0.1, 0.25, 0.5, 1.0):
        print(f"   {t:>4} s/call -> {3 * PAYMENTS * t / 60:6.0f} min per payment loop, "
              f"{(4 * exceptions // 3 + 40) * t / 60 + 5 + 0.8:5.1f} min with file import")
