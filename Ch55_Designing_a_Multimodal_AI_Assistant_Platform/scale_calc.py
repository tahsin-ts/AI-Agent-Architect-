"""Step 8 worked numbers for the field-service assistant.
Labels: [S] from the simulation (eval.py, perf.py, compare),
[A] assumed, [D] derived from those by the formula shown."""
import math

DAY = 25_000            # [A] questions a day (Scenario 1)
PEAK = 3.0              # [A] busiest hour / average hour
PROMPT = 1_600          # [S] tokens a question: 4 chunks + rules
OUT = 120               # [A] answer tokens
USD_IN, USD_OUT = 3e-6, 15e-6   # [A] $ per token
W = 2.4                 # [A] seconds a question end to end
MANUALS = 600           # [A] manuals in the library today
PAGES = 150             # [A] pages a manual
CHUNKS = 12             # [A] chunks a page after splitting rows
DIM, BYTES = 1536, 4    # [A] embedding size, float32
SCANNED = 0.15          # [A] share of pages that are scans
FIGS = 0.6              # [A] figures a page
OCR_USD, VLM_USD = 0.0015, 0.004   # [A] $ a page, $ a figure
EMB_USD = 0.02e-6       # [A] $ an embedding token
CHUNK_TOK = 150         # [S] tokens a chunk
CHANGE = 0.03           # [A] pages changed by bulletins a month

def row(x):
    lam = DAY * x / 86400 * PEAK
    L = lam * W                          # Little's law
    workers = math.ceil(L / 0.7)          # keep them 70% busy
    usd = DAY * x * (PROMPT * USD_IN + OUT * USD_OUT)
    tpm = lam * (PROMPT + OUT) * 60
    return lam, L, workers, usd, tpm

print(f"per question: {PROMPT} in + {OUT} out = "
      f"${PROMPT * USD_IN + OUT * USD_OUT:.4f} [D]")
print(" x  peak/s  in-flight  workers   $/day     TPM")
for x in (1, 10, 100):
    lam, L, w, usd, tpm = row(x)
    print(f"{x:>3} {lam:7.2f} {L:10.1f} {w:8} {usd:8,.0f} "
          f"{tpm:9,.0f}")
pages = MANUALS * PAGES
chunks = pages * CHUNKS
gb = chunks * DIM * BYTES / 1e9
print(f"library: {MANUALS} manuals x {PAGES} pages = {pages:,} "
      f"pages [D]; x {CHUNKS} = {chunks:,} chunks [D]")
print(f"vectors: {chunks:,} x {DIM} x {BYTES} B = {gb:.1f} GB "
      f"[D]; with int8 {gb / 4:.1f} GB [D]")
first = (pages * SCANNED * OCR_USD + pages * FIGS * VLM_USD
         + chunks * CHUNK_TOK * EMB_USD)
print(f"first load: OCR ${pages * SCANNED * OCR_USD:,.0f} + captions "
      f"${pages * FIGS * VLM_USD:,.0f} + embeddings "
      f"${chunks * CHUNK_TOK * EMB_USD:,.0f} = ${first:,.0f} [D]")
month = first * CHANGE
print(f"bulletins a month ({CHANGE:.0%} of pages, cache by hash): "
      f"${month:,.0f} [D]; without the cache (re-run whole manuals, "
      f"say 1 in 5 manuals touched): ${first * 0.2:,.0f} [D]")
print("sensitivity: $ a day at 1x by chunks shown and answer length")
for k in (2, 4, 8):
    cells = []
    for out in (60, 120, 300):
        p = k * CHUNK_TOK + 1_000
        cells.append(f"${DAY * (p * USD_IN + out * USD_OUT):6,.0f}")
    print(f"  k={k}  out 60, 120, 300: " + "  ".join(cells))
