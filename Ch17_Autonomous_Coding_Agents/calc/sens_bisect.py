# Scenario 05 sensitivity: how right each agent is as the office-runner flake rate and the
# history length change (culprit placed anywhere). 4,000 seeded nights per cell.
import random
import sim_bisect as sb


def office_rate(rate, fn, n=64, culprit=41, nights=4000, spread=False):
    sb.N, sb.CULPRIT = n, culprit
    orig = sb.run_tests
    def rt(c, rng, office):
        f = [sb.SIG] if c >= culprit else []
        if rng.random() < (rate if office else .02):
            f.append(("test_report_dates", "AssertionError", "date"))
        return f
    sb.run_tests = rt
    rng, right = random.Random(7), 0
    for _ in range(nights):
        if spread:                                  # culprit anywhere in the history
            culprit = rng.randint(1, n)
        right += fn(rng)[0] == culprit
    sb.run_tests = orig
    sb.N, sb.CULPRIT = 64, 41
    return right / nights


print("office-runner flake rate:   5%     10%     20%     40%")
for name, fn in (("today", sb.today), ("repeats x3", sb.repeats), ("fix", sb.fixed)):
    print(f"   {name:12}" + "".join(f"{office_rate(r, fn):8.1%}" for r in (.05, .10, .20, .40)))
print("history length, culprit anywhere:   16      64     256    1024")
for name, fn in (("today", sb.today), ("fix", sb.fixed)):
    cells = [office_rate(.20, fn, n, spread=True) for n in (16, 64, 256, 1024)]
    print(f"   {name:12}" + "".join(f"{c:8.1%}" for c in cells))
