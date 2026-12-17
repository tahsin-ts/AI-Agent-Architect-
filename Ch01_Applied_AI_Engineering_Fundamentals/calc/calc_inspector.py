"""Scenario 03 worked numbers: Railmark Inspection, cloud vs on-phone vs hybrid.

Every input is an assumption for the interview [A]; results are derived [D] or simulated with a seed [S].
Run: python3 calc_inspector.py   (output saved to out/calc_inspector.txt)
"""
import itertools
import random

INSPECTORS, NOTES_DAY, DAYS = 600, 25, 22          # [A]
PRICE = 0.004                                       # [A] cloud model, dollars a note
OLD_SHARE = 0.30                                    # [A] phones that cannot run a 3B model
SEV1_RATE = 1 / 500                                 # [A] severity-1 share of notes

CRIT = ["Works without signal", "Report accuracy", "Severity-1 alert speed", "Cost and operations",
        "Runs on the whole fleet"]
W = [0.30, 0.25, 0.25, 0.10, 0.10]                  # [A]
SCORES = {"A Cloud": [1, 5, 1, 4, 5], "B Phone": [5, 3, 5, 3, 2], "C Hybrid": [5, 5, 5, 3, 4]}   # [A]


def weighted(w):
    return {k: sum(a * b for a, b in zip(w, s)) for k, s in SCORES.items()}


def alert_minutes(path, rng):
    """Minutes from seeing a severity-1 defect to the operator hearing of it [S]."""
    in_signal = rng.random() < 0.5                       # half the working day has signal [A]
    dead_left = 0 if in_signal else rng.expovariate(1 / 45)   # rest of a dead spell, mean 45 min [A]
    if path == "cloud":                                  # note waits for signal, then the model reads it
        return dead_left + rng.uniform(0.5, 2.0)
    # button over radio: pressed at once 95%; word-list reminder catches 80% of the rest [A]
    r = rng.random()
    if r < 0.95:
        return rng.uniform(0.5, 1.5)
    if r < 0.95 + 0.05 * 0.80:
        return rng.uniform(1.5, 4.0)
    return dead_left + rng.uniform(0.5, 2.0)            # missed: arrives with the sync, like cloud


def main():
    notes = INSPECTORS * NOTES_DAY * DAYS
    print("== 1. Volume and cost [D]")
    print(f"  notes a month: {INSPECTORS} x {NOTES_DAY} x {DAYS} = {notes:,}")
    print(f"  cloud cost: {notes:,} x ${PRICE} = ${notes*PRICE:,.0f} a month")
    print(f"  phones: {INSPECTORS}; old (no 3B model): {int(INSPECTORS*OLD_SHARE)}; "
          f"replacing them at £350 = £{int(INSPECTORS*OLD_SHARE)*350:,}")
    sev1 = notes * SEV1_RATE
    print(f"  severity-1 notes: {sev1:,.0f} a month, {sev1/DAYS:.0f} a working day")

    print("\n== 2. Weighted decision (scores 1-5, weights) [A] -> totals [D]")
    for k, v in weighted(W).items():
        print(f"  {k:9s} {v:.2f}")
    print("  working for C: " + " + ".join(f"{w:.2f} x {s}" for w, s in zip(W, SCORES["C Hybrid"])) +
          f" = {weighted(W)['C Hybrid']:.2f}")

    print("\n== 3. Sensitivity of the weights: move 10 points from one criterion to another [D]")
    wins, worst = {}, (9, None)
    for i, j in itertools.permutations(range(5), 2):
        w = W[:]
        if w[i] < 0.10:
            continue
        w[i] -= 0.10; w[j] += 0.10
        t = weighted(w); best = max(t, key=t.get)
        wins[best] = wins.get(best, 0) + 1
        gap = t["C Hybrid"] - max(v for k, v in t.items() if k != "C Hybrid")
        if gap < worst[0]:
            worst = (gap, f"{CRIT[i]} -> {CRIT[j]}")
    print(f"  {sum(wins.values())} moves; winner counts: {wins}")
    print(f"  smallest lead for C: {worst[0]:.2f} when 10 points move from {worst[1]}")
    print("  offline weight swept 0.10..0.50 (others scaled to fill the rest):")
    for wo in (0.10, 0.20, 0.30, 0.40, 0.50):
        rest = [x / 0.70 * (1 - wo) for x in W[1:]]
        t = weighted([wo] + rest)
        print(f"    offline {wo:.2f}: " + "  ".join(f"{k[0]} {v:.2f}" for k, v in t.items()))

    print("\n== 4. Severity-1 alerts, 660 events simulated per path [S]")
    for path in ("cloud", "button"):
        rng = random.Random(21)
        mins = sorted(alert_minutes(path, rng) for _ in range(660))
        within = sum(m <= 15 for m in mins) / len(mins)
        print(f"  {path:6s}: within 15 min {within:.1%}; median {mins[len(mins)//2]:.1f} min; "
              f"p95 {mins[int(0.95*len(mins))]:.1f} min; worst {mins[-1]:.0f} min")

    print("\n== 5. Report accuracy and when the final report exists [D]")
    draft_share = 1 - OLD_SHARE
    print(f"  phone draft on {draft_share:.0%} of phones at 86%; old phones: word list only")
    print(f"  final report after cloud re-read: 95% fields right; inspector confirms where draft and final differ")
    diff = 0.95 * 0.14 + 0.05 * 0.86       # final right & draft wrong, or final wrong & draft right
    print(f"  notes where draft and final differ (new phones): about {diff:.0%} -> "
          f"{notes*draft_share*diff/INSPECTORS/DAYS:.1f} confirmations per inspector a day")

    print("\n== 6. Scaling: 1x, 10x, 100x inspectors [D]")
    print(f"  {'':40s}{'1x':>12s}{'10x':>12s}{'100x':>12s}")
    for lab, f, fmt in [("inspectors", lambda k: INSPECTORS * k, "{:,.0f}"),
                        ("notes a month", lambda k: notes * k, "{:,.0f}"),
                        ("cloud cost a month ($)", lambda k: notes * k * PRICE, "{:,.0f}"),
                        ("sync calls a minute, end of shift (40%)", lambda k: INSPECTORS * NOTES_DAY * k * 0.40 / 60, "{:,.0f}"),
                        ("severity-1 alerts a day", lambda k: INSPECTORS * NOTES_DAY * k * SEV1_RATE, "{:,.0f}"),
                        ("confirmations a day (all inspectors)", lambda k: INSPECTORS * k * notes*draft_share*diff/INSPECTORS/DAYS, "{:,.0f}")]:
        print(f"  {lab:40s}" + "".join(f"{fmt.format(f(k)):>12s}" for k in (1, 10, 100)))

    print("\n== 7. Sensitivity: cloud cost a month, price per note x volume [D]")
    print("  " + "price".ljust(10) + "".join(f"{v:>12s}" for v in ("1x", "2x", "10x")))
    for pr in (0.002, 0.004, 0.008):
        print(f"  ${pr:<9}" + "".join(f"{'$' + format(round(notes*k*pr), ','):>12s}" for k in (1, 2, 10)))


if __name__ == "__main__":
    main()
