# Step 8 scaling: the weekly build at today's size, 10x and 100x. [M] measured here, [A] assumed, [D] derived.
import json
lines = open("out/train_v2.jsonl").read().splitlines()
tok = sum(len(l) for l in lines) / len(lines) / 4               # [M] ~4 chars a token, a rough rule
RAW, KEPT = 2747, 1453                                           # [M] rows in, rows after dedup + decon
REVIEW_SHARE = 948 / 1453                                        # [M] audit queue / rows (slices + CV)
SEC, RATE = 20, 30                                               # [A] seconds a row, $ an hour
FT_USD_PER_MTOK, EPOCHS = 8.0, 3                                 # [A] fine-tune price, epochs
SAMPLE = 180                                                     # [M] audit sample, fixed in size
print(f"tokens per training line ~{tok:.0f} [M]")
print(f"{'scale':<6}{'raw rows':>10}{'kept':>9}{'review rows':>13}{'hours':>8}{'review $':>10}"
      f"{'train tok':>11}{'job $':>8}{'dedup s*':>10}")
for k, dd in ((1, 0.24), (10, 0.24 * 10 * 1.5), (100, 0.24 * 100 * 1.5)):
    raw, kept = RAW * k, KEPT * k
    rv = REVIEW_SHARE * kept
    hrs = rv * SEC / 3600
    ttok = kept * 0.84 * tok * EPOCHS
    print(f"{k:>3}x  {raw:>10,}{kept:>9,}{rv:>13,.0f}{hrs:>8.1f}{hrs * RATE:>10,.0f}"
          f"{ttok / 1e6:>10.1f}M{ttok / 1e6 * FT_USD_PER_MTOK:>8.0f}{dd:>10.1f}")
print("* dedup with MinHash LSH grows about linearly [A]; the plain inverted index measured 10.3 s at 8x (perf.txt)")
print("review once, keep forever: after the first full audit only NEW rows need review each week [D]")
for k in (1, 10, 100):
    new = 0.08 * KEPT * k                                        # [A] 8% of rows are new each week
    print(f"{k:>3}x  new rows a week {new:>8,.0f}  review ~{REVIEW_SHARE * new * SEC / 3600:>6.1f} h"
          f"  (~${REVIEW_SHARE * new * SEC / 3600 * RATE:,.0f})")
