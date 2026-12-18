# Scenario 5 numbers: the triage that got worse every month.
# [A] assumed, [D] derived, [M] measured by the audit, [S] simulated.
import math
import random

AUTO_PER_WEEK = 348          # [M] auto-sent emails a week at launch
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
# true precision of auto-sends per month [M by the later audit]
TRUE_PREC = [0.993, 0.991, 0.981, 0.964, 0.952, 0.940]
COMPLAIN = 0.08              # [A] share of wrong replies that complain
NEW_TERMS = [0.4, 0.6, 3.1, 6.8, 8.2, 9.5]  # [M] % emails with words
                                              # unseen in the eval set


def dashboard(prec):
    """The launch dashboard: precision from complaints only."""
    wrong = AUTO_PER_WEEK * 4.3 * (1 - prec)
    complaints = wrong * COMPLAIN
    return 1 - complaints / (AUTO_PER_WEEK * 4.3)


def table_months():
    print("Month by month")
    print(f"{'month':6s}{'dashboard':>10s}{'true':>7s}{'wrong/mo':>9s}"
          f"{'new words':>10s}")
    for m, p, nt in zip(MONTHS, TRUE_PREC, NEW_TERMS):
        print(f"{m:6s}{dashboard(p):>10.1%}{p:>7.1%}"
              f"{AUTO_PER_WEEK*4.3*(1-p):>9.0f}{nt:>9.1f}%")


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p**i * (1 - p)**(n - i)
               for i in range(k + 1))


def audit_power(n, bar=0.97, good=0.993, bad=0.95, alpha=0.05):
    """Alarm when errors in a sample of n exceed the cut-off."""
    cut = 0
    while 1 - binom_cdf(cut, n, 1 - good) > alpha:
        cut += 1
    detect = 1 - binom_cdf(cut, n, 1 - bad)
    return cut, detect


def table_audit():
    print("\nWeekly audit: sample auto-sent emails, two people label")
    print(f"{'sample':>7s}{'alarm at':>10s}{'catches 95%':>13s}"
          f"{'hours/wk':>9s}")
    for n in (25, 50, 100, 200):
        cut, det = audit_power(n)
        print(f"{n:>7d}{'>' + str(cut) + ' wrong':>10s}{det:>13.1%}"
              f"{n * 1.5 / 60:>9.1f}")


def weeks_to_detect(n, trials=4000, seed=5):
    """Weeks from a drop to 95% until the audit alarms [S]."""
    r = random.Random(seed)
    cut, _ = audit_power(n)
    total = 0
    for _ in range(trials):
        w = 1
        while sum(r.random() < 0.05 for _ in range(n)) <= cut:
            w += 1
        total += w
    return total / trials


def table_detect():
    print("\nTime to notice a drop to 95% precision")
    for n in (25, 50, 100):
        print(f"  audit of {n:>3d}/week: {weeks_to_detect(n):.1f} weeks")
    d0, d5 = dashboard(TRUE_PREC[0]), dashboard(TRUE_PREC[-1])
    print(f"  complaints dashboard: {d0:.1%} -> {d5:.1%} in six months,"
          f" a {100*(d0-d5):.1f}-point move nobody alarms on")
    first = next(m for m, nt in zip(MONTHS, NEW_TERMS) if nt > 2.0)
    print(f"  new-word monitor (alarm above 2%): fires in {first}")


# A/B test for model v2 against v1 on routed drafts [A]
def ab_sample(p1=0.91, p2=0.94, alpha=0.05, power=0.8):
    za, zb = 1.96, 0.84
    pbar = (p1 + p2) / 2
    n = ((za * math.sqrt(2 * pbar * (1 - pbar)) +
          zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 /
         (p2 - p1) ** 2)
    return math.ceil(n)


def table_release():
    print("\nReleasing model v2")
    n = ab_sample()
    routed = 1_360                       # [M] routed drafts a week (S01)
    print(f"  A/B on queue accuracy 91% -> 94%: {n} drafts per arm = "
          f"{2 * n / routed:.1f} weeks at 50/50")
    print(f"  shadow first: v2 labels every email, sends nothing, "
          f"1 week, 2,100 emails compared with v1")


if __name__ == "__main__":
    table_months()
    table_audit()
    table_detect()
    table_release()
