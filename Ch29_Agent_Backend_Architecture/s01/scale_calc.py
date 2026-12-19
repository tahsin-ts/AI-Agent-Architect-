# Step 8: the run service at 1x, 3x and 10x. 1x is the full launch:
# 1,400 customer accounts. Labels: [D] given, [A] assumed, [S] sum.
ACCOUNTS = 1400                     # [D]
RUNS_PER_ACCOUNT_DAY = 18           # [D] from the pilot
PEAK = 3.0                          # busiest hour vs average [A]
STEPS = 4.6                         # steps per run, pilot mean [M]
RUN_S = 15.0                        # model + tool seconds a run [A]
WRITES_PER_STEP = 4                 # step, message, run, tool [S]
KB_PER_RUN = 6.0                    # rows and indexes [A]
MODEL_USD = 0.004                   # per run, mocked price [A]
WORKER_SLOTS = 50                   # runs one worker host holds [A]

print(f"{'':30}{'1x':>10}{'3x':>10}{'10x':>10}")
rows = {}
for x in (1, 3, 10):
    runs = ACCOUNTS * x * RUNS_PER_ACCOUNT_DAY
    per_min = runs / 1440 * PEAK
    busy = per_min / 60 * RUN_S          # runs in flight, peak
    writes = per_min / 60 * STEPS * WRITES_PER_STEP
    rows[x] = [runs, per_min, busy, -(-busy // WORKER_SLOTS),
               writes, runs * 30 * KB_PER_RUN / 1e6,
               runs * MODEL_USD]
names = ["Runs a day", "Runs a minute, busiest hour",
         "Runs in flight, busiest hour", "Worker hosts (50 slots)",
         "DB writes a second, peak", "Storage a month (GB)",
         "Model cost a day ($)"]
for i, n in enumerate(names):
    print(f"{n:30}" + "".join(f"{rows[x][i]:>10,.1f}"
                              if rows[x][i] < 100 else
                              f"{rows[x][i]:>10,.0f}"
                              for x in (1, 3, 10)))
