"""Scenario 04 worked numbers: load, index size, edge slice, latency
budget, what the validation sets can prove, scaling, sensitivity and the
return. Inputs are assumptions for the design [A]; outputs derived [D]."""
import math

TECHS, Q_SHIFT, PEAK_SHARE = 840, 8, 0.15
MANUAL_CHUNKS, WO_CONFIRMED, DIMS = 900_000, 1_300_000, 1024
PLANT_MANUAL, PLANT_WO = 315_000, 93_000
EMBED_PER_S = 2000                      # chunks a second on one GPU [A]

print("== Load and index")
q = TECHS * Q_SHIFT
print(f"  questions a day {q:,}; peak hour {q * PEAK_SHARE:,.0f} ({q * PEAK_SHARE / 3600:.2f}/s)")
chunks = MANUAL_CHUNKS + WO_CONFIRMED
print(f"  chunks {chunks / 1e6:.1f}M; vectors float32 {chunks * DIMS * 4 / 1e9:.1f} GB, "
      f"int8 {chunks * DIMS / 1e9:.1f} GB")
plant = PLANT_MANUAL + PLANT_WO
print(f"  one plant slice {plant:,} chunks = {plant * DIMS * 4 / 1e9:.1f} GB float32, "
      f"{plant * DIMS / 1e9:.2f} GB int8")
print(f"  full re-embed on one GPU {chunks / EMBED_PER_S / 60:.0f} min")

print("\n== Latency budget (edge)")
budget = [("tag scan + asset lookup", 0.05), ("filtered hybrid search", 0.15),
          ("rerank top 40", 0.25), ("generate answer", 2.5)]
for k, v in budget:
    print(f"  {k:24} {v * 1000:6.0f} ms")
print(f"  total {sum(v for _, v in budget):.2f} s")

print("\n== What a validation set proves (zero failures, 95%)")
for n, what in ((600, "golden questions, wrong revision"), (200, "red-team prompts, not refused"),
                (2000, "golden questions, all plant types")):
    print(f"  {n:5,} {what}: rate below {1 - 0.05 ** (1 / n):.2%}")
for p in (0.005, 0.001):
    print(f"  to prove below {p:.1%}: {math.ceil(math.log(0.05) / math.log(1 - p)):,} cases")

print("\n== Scaling (x = technicians and documents)")
rows = [("questions a day", lambda x: q * x),
        ("peak questions a second", lambda x: q * x * PEAK_SHARE / 3600),
        ("chunks (millions)", lambda x: chunks * x / 1e6),
        ("vectors int8, GB", lambda x: chunks * x * DIMS / 1e9),
        ("full re-embed, hours on 1 GPU", lambda x: chunks * x / EMBED_PER_S / 3600),
        ("nightly changed chunks, 1%", lambda x: chunks * x * 0.01),
        ("re-embed of changes, minutes", lambda x: chunks * x * 0.01 / EMBED_PER_S / 60)]
for name, f in rows:
    print(f"  {name:32}" + "".join(f"{f(x):14,.2f}" for x in (1, 10, 100)))

print("\n== Sensitivity: spec answers on the wrong revision, %")
print("  P = scan share x (1 - CMMS accuracy) + (1 - scan share) x 3% wrong pick when asked [A]")
print(f"  {'CMMS revision accuracy':24}" + "".join(f"{s:>10.0%} scan" for s in (0.7, 0.9, 0.99)))
for acc in (0.95, 0.99, 0.999):
    print(f"  {acc:<24.1%}" + "".join(f"{100 * (s * (1 - acc) + (1 - s) * 0.03):14.2f}"
                                      for s in (0.7, 0.9, 0.99)))

print("\n== Return")
MIN_SAVED, RATE, SHIFTS = 25, 66 / 60, 250          # min a shift, $ a min, shifts a year [A]
SEAT, EDGE = 40, 18_000                              # $ a month a technician, $ a year a plant [A]
value = TECHS * MIN_SAVED * RATE * SHIFTS
cost = TECHS * SEAT * 12 + 14 * EDGE
print(f"  search time value ${value:,.0f}; cost ${cost:,.0f}; net ${value - cost:,.0f}")
print(f"  break-even {cost / (TECHS * RATE * SHIFTS):.1f} min a shift")
