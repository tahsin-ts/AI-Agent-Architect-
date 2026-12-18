# Step 8: what changes at 1x, 3x and 10x email volume. Labels:
# [D] from our data, [M] measured by perf.py/sim.py, [A] assumption,
# [S] simple sum or product of the others.
BASE = 2100              # emails a week now [D]
TOKENS = 439             # mean tokens per call [M] (sim.py inputs)
PRICE = 0.003            # USD per 1,000 tokens [A]
PEAK = 0.18              # share of a day's mail in the 9-10am hour [A]
MODEL_P95 = 1.9          # seconds [A]
AUTO_SHARE = 348 / 2100  # gated + rules, sends per email [M]
PREC = 0.993             # auto precision, gated + rules [M]
LABEL_MIN = 1.5          # minutes for two people to label one email [A]
EVAL_N = 634             # eval set size [D]
REFRESH = 0.25           # share of eval set relabelled each month [A]
WORK = 482               # email hours a week before AI [D]
SAVED = 140              # hours saved a week, gated + rules [M]

print(f"{'':<34}{'1x':>9}{'3x':>9}{'10x':>9}")
rows = []
for name, f, tag in [
    ("emails a week", lambda k: BASE * k, "[D]"),
    ("model cost a week, USD",
     lambda k: BASE * k * TOKENS / 1000 * PRICE, "[S]"),
    ("peak emails a minute (9-10am)",
     lambda k: BASE * k / 5 * PEAK / 60, "[S]"),
    ("calls in flight at p95",
     lambda k: BASE * k / 5 * PEAK / 3600 * MODEL_P95, "[S]"),
    ("auto-sent a week", lambda k: BASE * k * AUTO_SHARE, "[S]"),
    ("wrong auto-sends a week",
     lambda k: BASE * k * AUTO_SHARE * (1 - PREC), "[S]"),
    ("team email hours left a week",
     lambda k: (WORK - SAVED) * k, "[S]"),
    ("eval relabel hours a month",
     lambda k: EVAL_N * REFRESH * LABEL_MIN / 60, "[S]"),
]:
    v = [f(k) for k in (1, 3, 10)]
    cells = "".join(f"{x:9.2f}" if x < 1 else f"{x:9.1f}" for x in v)
    print(f"{name:<34}{cells}  {tag}")
