# Latency and daily cost of the old and new paths, from closed-form models.
# Latency models match the mocks in orchestrator.py; prices are ASSUMPTIONS.
import math

def tokens(w, h, tile=512):                       # assumed tile-based image tokens
    return 85 + 170 * math.ceil(w / tile) * math.ceil(h / tile)

def vlm_seq(n, batch=8):                          # sequential batched calls
    return sum(0.40 + 0.08 * min(batch, n - i) for i in range(0, n, batch))

def old_latency(video_s, audio_s=90, photos=8, raw_mb=32.6):
    return (0.02 * raw_mb * 4 / 3 + vlm_seq(round(2 * video_s))
            + 0.30 + 0.05 * audio_s + photos * 0.48 + 0.8 + 4 * 3.4 + 0.03 * raw_mb)

def new_latency(video_s, longest_chunk_s=30, unique=6):
    keyframes = 1 + math.ceil(video_s * 8 / 60)    # 9 per 60 s (Step 5.2)
    video = max(0.40 + 0.08 * min(8, keyframes - i) for i in range(0, keyframes, 8))
    return 0.05 + max(video, 0.30 + 0.05 * longest_chunk_s, 0.40 + 0.08 * unique) + 0.8

if __name__ == "__main__":
    print(f"{'video s':>8} {'old s':>7} {'new s':>7} {'speed-up':>9}")
    for v in (10, 30, 45, 60):
        print(f"{v:>8} {old_latency(v):>7.2f} {new_latency(v):>7.2f} "
              f"{old_latency(v) / new_latency(v):>8.1f}x")

    # Fleet: 400,000 listings a day; 85% have a 35 s video, 70% a 75 s voice note.
    N, VID, AUD, PHOTOS = 400_000, 0.85 * 35, 0.70 * 75, 4.5
    RETRY = 1.466                                     # 46.6% time out and retry once
    PRICE_TOK, PRICE_ASR_MIN, PRICE_IMG = 3.0 / 1e6, 0.006, 0.02   # ASSUMED prices
    old = {"vlm tokens": RETRY * (2 * VID * tokens(1280, 720) + PHOTOS * tokens(4000, 3000)),
           "asr minutes": RETRY * AUD / 60, "images": RETRY * 4}
    new = {"vlm tokens": (8 / 60) * VID * tokens(1280, 720) + 0.69 * PHOTOS * tokens(1024, 768),
           "asr minutes": 0.73 * AUD / 60, "images": 4}
    price = {"vlm tokens": PRICE_TOK, "asr minutes": PRICE_ASR_MIN, "images": PRICE_IMG}
    print(f"\n{'per listing':<12} {'old':>10} {'new':>10}   {'old $/day':>10} {'new $/day':>10}")
    for k in old:
        print(f"{k:<12} {old[k]:>10,.1f} {new[k]:>10,.1f}   "
              f"{N * old[k] * price[k]:>10,.0f} {N * new[k] * price[k]:>10,.0f}")
    tot = lambda d: N * sum(d[k] * price[k] for k in d)
    print(f"{'total':<12} {'':>10} {'':>10}   {tot(old):>10,.0f} {tot(new):>10,.0f}")
