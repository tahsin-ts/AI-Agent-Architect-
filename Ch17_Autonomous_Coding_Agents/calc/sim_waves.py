# Scenario 04: big-bang rollout against gated waves, 2,000 seeded campaigns. In each campaign a
# latent codemod defect (like the tuple timeout of Step 5.6) sits in a random share of repositories;
# CI catches it in some, the 48-hour deploy gate in others [A]. With waves, a defect found in one wave
# is fixed in the codemod before the next wave starts.
import random

WAVES = [6, 30, 120, 144]
P_HAS, P_CI, P_GATE = .04, .40, .90          # repo has the pattern / CI catches it / gate sees it [A]


def campaign(rng, waves):
    broken_prod, fixed, weeks = 0, False, 0
    for n in waves:
        weeks += 1 if n <= 30 else 2
        found = False
        for _ in range(n):
            if fixed or rng.random() >= P_HAS:
                continue
            if rng.random() < P_CI:
                found = True                  # red CI: PR never merges, codemod is fixed
                continue
            broken_prod += 1                  # merged and deployed with the defect
            if rng.random() < P_GATE:
                found = True
        if found:
            fixed = True
    return broken_prod, weeks


if __name__ == "__main__":
    for name, waves in (("big bang (300 at once)", [300]), ("four gated waves", WAVES)):
        rng = random.Random(42)
        runs = [campaign(rng, waves) for _ in range(2000)]
        b = sorted(r[0] for r in runs)
        print(f"{name:24} repos deployed with the defect: mean {sum(b) / len(b):.1f}, "
              f"median {b[len(b) // 2]}, 95th percentile {b[int(len(b) * .95)]}; "
              f"campaigns with none: {sum(x == 0 for x in b) / len(b):.0%}")
    print("sensitivity to how often CI catches the defect (four waves)")
    for p in (.1, .4, .8):
        P_CI = p
        rng = random.Random(42)
        b = [campaign(rng, WAVES)[0] for _ in range(2000)]
        print(f"   CI catches {p:.0%}: mean repos deployed with the defect {sum(b) / len(b):.1f}")
