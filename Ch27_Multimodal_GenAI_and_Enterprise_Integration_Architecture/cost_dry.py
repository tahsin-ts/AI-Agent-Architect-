# Dry run of cost.py for one row: a 60 s video, 90 s voice note, 8 photos.
old = [("decode: 0.02 * 43.47 MB", 0.02 * 32.6 * 4 / 3),
       ("video: 15 calls, 120 frames", 15 * 0.40 + 0.08 * 120),
       ("asr: 0.30 + 0.05 * 90", 0.30 + 0.05 * 90),
       ("photos: 8 * 0.48", 8 * 0.48),
       ("fuse (text LLM)", 0.8),
       ("generate: 4 * 3.4", 4 * 3.4),
       ("blob write: 0.03 * 32.6", 0.03 * 32.6)]
for name, s in old:
    print(f"old  {name:<28} {s:6.2f} s")
print(f"old  {'total (all in a row)':<28} {sum(s for _, s in old):6.2f} s")
branches = {"keyframes: 0.40 + 0.08 * 8": 0.40 + 0.08 * 8,
            "asr, longest chunk 30 s": 0.30 + 0.05 * 30,
            "photos: 0.40 + 0.08 * 6": 0.40 + 0.08 * 6}
for name, s in branches.items():
    print(f"new  {name:<28} {s:6.2f} s")
crit = max(branches.values())
label = f"refs 0.05 + {crit:.2f} + fuse 0.8"
print(f"new  {label:<28} {0.05 + crit + 0.8:6.2f} s")
