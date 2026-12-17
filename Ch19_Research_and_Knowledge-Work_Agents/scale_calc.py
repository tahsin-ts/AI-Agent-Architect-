"""Step 8 worked numbers for scaling Diligence Desk. Labels:
[M] measured here, [A] assumed, [D] derived from those."""
import math

BRIEFS = 40              # [A] briefs a day today
PAGES = 150              # [A] pages fetched per brief
HIT = 0.40               # [A] pages already in the shared index
T_FETCH = 0.8            # [A] seconds per page, network + parse
PEAK = 4.0               # [A] busiest hour / average hour
TOP_DOMAIN = 0.08        # [A] share of pages from the busiest site
TOK_DOC = 1_500          # [A] tokens per page into the extractor
USD_TOK = 3e-6           # [A] $ per input token
KEEP_DAYS = 90           # [A] index keeps pages this long
PAIR_S = 21.87 / 1_999_000    # [M] scale.py exact, s per pair
LSH_S = 0.28 / 2_000          # [M] scale.py LSH, s per document

print(" x  briefs/d  pages/d  index docs  exact/day   LSH/day"
      "   $/day  top site req/s")
for x in (1, 10, 100):
    b = BRIEFS * x
    pages = b * PAGES * (1 - HIT)                       # [D]
    index = pages * KEEP_DAYS                           # [D]
    exact = pages * index * PAIR_S      # new pages x index [D]
    lsh = pages * LSH_S                 # new pages, lookups [D]
    usd = pages * TOK_DOC * USD_TOK                     # [D]
    top = pages / 86400 * PEAK * TOP_DOMAIN             # [D]
    print(f"{x:>3} {b:9,} {pages:8,.0f} {index:11,.0f} "
          f"{exact / 3600:8,.1f} h {lsh:7.1f} s {usd:7,.0f} "
          f"{top:10.2f}")
w = BRIEFS * PAGES * (1 - HIT) / 86400 * PEAK * T_FETCH
print(f"fetch workers busy at peak, 1x: {w:.2f}; 100x: {w * 100:.0f}")
print("sensitivity: $/day at 10x (pages per brief x cache hit)")
for p in (100, 150, 300):
    row = [10 * BRIEFS * p * (1 - h) * TOK_DOC * USD_TOK
           for h in (0.2, 0.4, 0.6)]
    print(f"  pages {p:3}  hit 20%, 40%, 60%: " +
          "  ".join(f"{v:7,.0f}" for v in row))
day1 = BRIEFS * PAGES * (1 - HIT)
print("sensitivity: exact comparison hours/day at 1x by index age")
for days in (7, 30, 90, 365):
    print(f"  keep {days:3} days: "
          f"{day1 * day1 * days * PAIR_S / 3600:6.1f} h")
