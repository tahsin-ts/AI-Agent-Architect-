# Step 8: what changes at 1x, 3x and 10x the full roll-out. Labels:
# [D] from our data, [M] measured by perf.py/sim.py, [A] assumption,
# [S] simple sum or product of the others.
HANDLERS = 420           # claims staff at full roll-out [D]
PER_DAY = 11             # questions per handler per day [D] (pilot)
PEAK = 0.16              # share of a day's questions in busiest hour [A]
MISS = 279 / 4400        # cache misses in the pilot [M]
MODEL_P95 = 2.6          # seconds [A]
TOKENS = 1600            # tokens per model call, 5 paragraphs [A]
PRICE = 0.003            # USD per 1,000 tokens [A]
SAVED = 147 / 40         # hours saved a week per handler [M] (sim.py)
CODE_MS = 2.3            # code path per question [M] (perf.py)
EVAL_N, REFRESH, LABEL_MIN = 460, 0.25, 3   # [D] [A] [A]

print(f"{'':<34}{'1x':>9}{'3x':>9}{'10x':>9}")
for name, f, tag in [
    ("people using it", lambda k: HANDLERS * k, "[D]"),
    ("questions a day", lambda k: HANDLERS * k * PER_DAY, "[S]"),
    ("questions a minute, busiest hour",
     lambda k: HANDLERS * k * PER_DAY * PEAK / 60, "[S]"),
    ("model calls a day (cache misses)",
     lambda k: HANDLERS * k * PER_DAY * MISS, "[S]"),
    ("model calls in flight at p95",
     lambda k: HANDLERS * k * PER_DAY * PEAK / 3600 * MISS
     * MODEL_P95, "[S]"),
    ("model cost a day, USD",
     lambda k: HANDLERS * k * PER_DAY * MISS * TOKENS / 1000
     * PRICE, "[S]"),
    ("CPU seconds a day, code path",
     lambda k: HANDLERS * k * PER_DAY * CODE_MS / 1000, "[S]"),
    ("hours saved a week", lambda k: HANDLERS * k * SAVED, "[S]"),
    ("eval relabel hours a month",
     lambda k: EVAL_N * REFRESH * LABEL_MIN / 60, "[S]"),
]:
    v = [f(k) for k in (1, 3, 10)]
    cells = "".join(f"{x:9.2f}" if x < 10 else f"{x:9.0f}" for x in v)
    print(f"{name:<34}{cells}  {tag}")
