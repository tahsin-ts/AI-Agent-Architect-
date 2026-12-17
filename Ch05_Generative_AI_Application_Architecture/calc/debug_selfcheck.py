"""Scenario 03, Step 4.5: the check that agreed with itself.

Release 3.2 replaced the schema-and-confidence check on easy support questions
with "ask the same small model whether its answer is right". Escalations fell and
the bill dropped, but kept answers got worse. Seeded simulation of 20,000 easy
support questions [S]. Run: python3 debug_selfcheck.py
"""
import random

SEED = 32
N = 20_000
GAP = 0.07      # questions the small model lacks the knowledge for [A]
SLIP = 0.03     # careless errors on the rest [A]


def answers(rng):
    rows = []
    for _ in range(N):
        gap = rng.random() < GAP
        wrong = gap or rng.random() < SLIP
        rows.append((wrong, gap, rng.random(), rng.random()))
    return rows


def independent(wrong, gap, r):
    """Schema check + confidence from a different model: errors look alike to it."""
    return (r < 0.60) if wrong else (r < 0.02)


def self_check(wrong, gap, r):
    """The same small model judges itself: it cannot see what it never knew."""
    if not wrong:
        return r < 0.01
    return r < (0.03 if gap else 0.70)


def run(check, rows, mid_pass=0.89):
    esc = kept_wrong = 0
    for wrong, gap, r, r2 in rows:
        if check(wrong, gap, r):
            esc += 1
            kept_wrong += r2 > mid_pass        # the mid model answers instead
        else:
            kept_wrong += wrong
    errors = sum(w for w, *_ in rows)
    caught = sum(1 for w, g, r, _ in rows if w and check(w, g, r))
    return esc, caught / errors, kept_wrong


def main():
    rows = answers(random.Random(SEED))
    errors = sum(w for w, *_ in rows)
    gaps = sum(g for _, g, *_ in rows)
    print(f"{N:,} easy support questions; small model wrong on {errors:,}"
          f" ({errors / N:.1%}), {gaps:,} of them knowledge gaps [S]")
    print()
    print("check                 escalated   catch rate   wrong answers kept   quality")
    for name, fn in (("release 3.1 independent", independent),
                     ("release 3.2 self-check", self_check)):
        esc, catch, kept = run(fn, rows)
        print(f"{name:<24}{esc:>7,} {esc / N:>5.1%} {catch:>10.1%}"
              f" {kept:>14,} {1 - kept / N:>12.1%}")
    print()
    print("weekly graded sample of 400 kept answers (seeded):")
    rng = random.Random(7)
    for name, fn in (("release 3.1", independent), ("release 3.2", self_check)):
        kept = [w for w, g, r, _ in rows if not fn(w, g, r)]
        sample = rng.sample(kept, 400)
        print(f"  {name}: {sum(sample)} of 400 failed the rubric")


if __name__ == "__main__":
    main()
