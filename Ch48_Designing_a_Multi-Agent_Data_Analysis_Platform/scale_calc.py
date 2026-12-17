"""Step 8 worked numbers for Analyst Desk. Labels: [A] assumed, [S] from the mock runs
(eval.py, debug_cache.py, compare_designs.py), [M] measured (perf.py), [D] derived."""
import math

DAY = 6_000            # [A] questions a day at launch (900 users)
PEAK = 4.0             # [A] busiest hour / average hour (Monday 9-10)
HOURS = 10             # [A] working hours a day carry the traffic
TRIES = 13 / 8         # [S] model calls per question, loop (eval.py)
HIT = 0.852            # [S] cache hit rate, scope+question+version key
T_MODEL = 2.5          # [A] seconds per model call (schema slice in)
T_WH = 0.8             # [A] seconds per warehouse query (answer)
T_CTRL = 0.3           # [A] seconds per control-total query
T_OURS = 0.029         # [M] guard+validate+audit per question (perf.py)
TIN, TOUT = 2_400, 180  # [A] tokens per model call, in and out
USD_IN, USD_OUT = 3e-6, 15e-6   # [A] $ per token
USD_WH = 0.002         # [A] $ per warehouse query (compute credits)
SLOTS = 32             # [A] warehouse concurrency slots for the desk
RPM_CAP = 4_000        # [A] model API requests per minute

attempt = T_MODEL + T_WH + T_CTRL                    # [D]
mean_s = TRIES * attempt + T_OURS                    # [D]
worst_s = 3 * attempt + T_OURS                       # [D]
call_usd = TIN * USD_IN + TOUT * USD_OUT             # [D]
miss_usd = TRIES * (call_usd + 2 * USD_WH)           # [D]
print(f"one attempt = {T_MODEL} + {T_WH} + {T_CTRL} = {attempt:.1f} s")
print(f"miss: mean {mean_s:.1f} s ({TRIES:.2f} tries), worst {worst_s:.1f} s (3 tries)")
print(f"model call ${call_usd:.4f}; a cache miss costs ${miss_usd:.4f}")
print(f"{'x':>4}{'q/day':>9}{'peak q/s':>10}{'misses/s':>10}{'model RPM':>11}"
      f"{'WH q/s':>8}{'WH busy':>9}{'slots %':>9}{'$/day':>8}")
rows = {}
for x in (1, 10, 100):
    q = DAY * x
    lam = q / (HOURS * 3600) * PEAK                  # peak questions/s
    miss = lam * (1 - HIT)
    rpm = miss * TRIES * 60
    whq = miss * TRIES * 2                           # answer + control
    busy = miss * TRIES * (T_WH + T_CTRL)            # Little's law
    usd = q * (1 - HIT) * miss_usd
    rows[x] = (busy, rpm)
    print(f"{x:>4}{q:>9,}{lam:>10.2f}{miss:>10.3f}{rpm:>11.1f}"
          f"{whq:>8.2f}{busy:>9.2f}{busy / SLOTS:>9.1%}{usd:>8.2f}")
for x in (1, 10, 100):
    busy, rpm = rows[x]
    print(f"{x}x: warehouse slots used {busy:.1f} of {SLOTS}; model RPM {rpm:.0f} of {RPM_CAP}")
first = min(SLOTS / rows[1][0], RPM_CAP / rows[1][1])
print(f"first limit reached at {first:.0f}x launch traffic "
      f"({'warehouse slots' if SLOTS / rows[1][0] < RPM_CAP / rows[1][1] else 'model RPM'})")
nocache = DAY * miss_usd
print(f"without the cache at 1x: ${nocache:.2f}/day, with it ${DAY * (1 - HIT) * miss_usd:.2f}/day")
print("sensitivity: warehouse slots busy at 10x peak")
print("  hit rate   tries 1.3   tries 1.62   tries 2.2")
for hit in (0.5, 0.7, 0.852):
    cells = []
    for tries in (1.3, TRIES, 2.2):
        lam = DAY * 10 / (HOURS * 3600) * PEAK
        cells.append(lam * (1 - hit) * tries * (T_WH + T_CTRL))
    print(f"  {hit:>7.1%}" + "".join(f"{c:>12.1f}" for c in cells))
print("sensitivity: router (compiler first) instead of loop, at 1x")
for name, calls in (("loop", 13 / 8), ("router", 12 / 8)):   # [S] compare_designs.py
    print(f"  {name:<7} model calls/question {calls:.2f}, "
          f"$/day {DAY * (1 - HIT) * calls * (call_usd + 2 * USD_WH):.2f}")
