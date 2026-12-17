# Scenario 3 numbers: forty storefronts, three web engineers.
# [A] assumed, [D] derived, [S] simulated here with a fixed seed.
import math
import random

TICKETS = 420                                   # [A] per month
MIX = {"content": .55, "component": .20, "bug": .15, "deps": .10}  # [A]
HUMAN_H = {"content": 1.0, "component": 6.0, "bug": 4.0, "deps": 2.0}
CAPACITY_H = 3 * 120                            # [A] focused hours/month
# agent first-pass success and review minutes per ticket class [A]
SINGLE = {"content": .90, "component": .55, "bug": .45, "deps": .80}
MULTI = {"content": .92, "component": .68, "bug": .58, "deps": .82}
REVIEW_MIN = {"content": 6, "component": 25, "bug": 20, "deps": 8}
FALLBACK = 0.8                     # [A] human time after a failed agent
TOKENS = {"single": 180_000, "multi": 400_000}  # [A] per ticket
USD_PER_M = 6.0                                 # [A] blended price


def hours(success=None):
    h = 0.0
    for k, share in MIX.items():
        n = TICKETS * share
        if success is None:
            h += n * HUMAN_H[k]
        else:
            h += n * (REVIEW_MIN[k] / 60 +
                      (1 - success[k]) * FALLBACK * HUMAN_H[k])
    return h


def table_capacity():
    print("Capacity per month")
    print(f"{'design':22s}{'eng hours':>10s}{'vs 360 h':>10s}"
          f"{'model $':>9s}")
    for name, s, tok in [("traditional", None, 0),
                         ("single agent", SINGLE, TOKENS["single"]),
                         ("multi-agent", MULTI, TOKENS["multi"])]:
        h = hours(s)
        cost = TICKETS * tok * USD_PER_M / 1e6
        print(f"{name:22s}{h:>10.0f}{h - CAPACITY_H:>+10.0f}"
              f"{cost:>9,.0f}")


# defects: rate per change, then share each gate catches [A]
DEFECT = {"human": .04, "agent": .07}
GATES = [("types, lint, unit", .40), ("E2E outcome tests", .35),
         ("canary waves", .60)]


def table_defects():
    print("\nDefects per month reaching shoppers")
    print(f"{'author':8s}{'made':>7s}" +
          "".join(f"{g[:12]:>14s}" for g, _ in GATES))
    for who, rate in DEFECT.items():
        made = TICKETS * rate
        left, row = made, []
        for _, catch in GATES:
            left *= 1 - catch
            row.append(left)
        print(f"{who:8s}{made:>7.1f}" + "".join(f"{x:>14.2f}"
                                               for x in row))


# canary: storefront traffic shares and detection power
SESS_PER_MIN = 900          # [A] checkout sessions/min, all storefronts
BASE_ERR, BAD_ERR = .005, .02   # [A] checkout error rate, good vs bad
WAVES = [("wave 1: 1 store", .025), ("wave 2: 4 stores", .10),
         ("wave 3: 15 stores", .375), ("wave 4: 20 stores", .50)]



def table_canary(minutes=15):
    print(f"\nCanary waves, {minutes}-minute soak (exact binomial, 1% false alarm)")
    print(f"{'wave':20s}{'traffic':>8s}{'sessions':>10s}{'detect':>8s}"
          f"{'failed if bad':>16s}")
    exposed = 0
    for name, share in WAVES:
        n = SESS_PER_MIN * minutes * share
        exposed += n
        print(f"{name:20s}{share:>8.1%}{n:>10.0f}{exact_gate(n)[1]:>8.1%}"
              f"{exposed * BAD_ERR:>16.0f}")


def mttr_sim(months=12, seed=88):
    r = random.Random(seed)
    manual, auto = [], []
    for _ in range(months * 3):                 # [A] 3 bad deploys/month
        ack = r.uniform(5, 35)                  # [A] page answered
        diag = r.uniform(10, 45)                # [A] find the change
        manual.append(ack + diag + r.uniform(5, 15))
        auto.append(r.uniform(3, 8) + r.uniform(1, 3))
    med = lambda xs: sorted(xs)[len(xs) // 2]   # noqa: E731
    print("\nTime to recover from a bad deploy, minutes [S]")
    print(f"  page a person, then roll back   median {med(manual):5.1f}"
          f"  worst {max(manual):5.1f}")
    print(f"  burn-rate alert, auto roll back  median {med(auto):5.1f}"
          f"  worst {max(auto):5.1f}")
    lost = SESS_PER_MIN * BAD_ERR
    print(f"  failed checkouts per bad deploy at full traffic: manual "
          f"{med(manual) * lost:.0f}, auto {med(auto) * lost:.0f} [D]")


def burn_rate():
    slo = .995                                  # [A] checkout success SLO
    budget = 1 - slo
    print("\nError budget burn (30-day budget 0.5%)")
    for err in (.01, .02, .05):
        rate = err / budget
        print(f"  error rate {err:.0%}: burn {rate:4.0f}x, budget gone in "
              f"{30 * 24 / rate:6.1f} h")


NIGHT_PER_MIN = 110        # [A] checkout sessions/min at 2 a.m.


def tail(n, p, k):
    """Chance of k or more errors in n sessions at error rate p."""
    return 1 - sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i)
                   for i in range(k))


def exact_gate(n, alpha=.01):
    """Smallest error count that alarms at 1%, and its detection power."""
    n, k = int(round(n)), 0
    while tail(n, BASE_ERR, k) > alpha:
        k += 1
    return k, tail(n, BAD_ERR, k)


def sessions_needed(target=.95):
    n = 10
    while exact_gate(n)[1] < target:
        n += 5
    return n


def debug_night(minutes=15):
    print("\nDebug: a 15-minute soak at 2 a.m. (exact binomial) [D]")
    for label, per in (("day", SESS_PER_MIN), ("night", NIGHT_PER_MIN)):
        miss = 1.0
        for name, share in WAVES[:3]:
            n = per * minutes * share
            k, det = exact_gate(n)
            miss *= 1 - det
            print(f"  {label:6s}{name:20s}{n:>6.0f} sessions  alarm at "
                  f"{k:>2d} errors  detect {det:6.1%}")
        print(f"  {label:6s}bad deploy reaches all 40 stores: {miss:.1%}")
    need = sessions_needed()
    print(f"  fix: soak until {need} sessions (95% detect)")
    for name, share in WAVES[:2]:
        print(f"    {name:20s}day {need / (SESS_PER_MIN * share):5.1f} min"
              f"   night {need / (NIGHT_PER_MIN * share):6.1f} min")


def scale():
    print("\nScaling the multi-agent design (same mix and rates) [D]")
    print(f"{'scale':6s}{'tickets':>8s}{'review h':>10s}{'redo h':>8s}"
          f"{'eng h':>7s}{'engineers':>10s}{'model $':>9s}")
    for k in (1, 3, 10):
        n = TICKETS * k
        rev = sum(n * s * REVIEW_MIN[c] / 60 for c, s in MIX.items())
        redo = sum(n * s * (1 - MULTI[c]) * FALLBACK * HUMAN_H[c]
                   for c, s in MIX.items())
        cost = n * TOKENS["multi"] * USD_PER_M / 1e6
        print(f"{k:>3d}x  {n:>8,d}{rev:>10.0f}{redo:>8.0f}{rev + redo:>7.0f}"
              f"{(rev + redo) / 120:>10.1f}{cost:>9,.0f}")


if __name__ == "__main__":
    table_capacity(); table_defects(); table_canary(); mttr_sim()
    burn_rate(); debug_night(); scale()
