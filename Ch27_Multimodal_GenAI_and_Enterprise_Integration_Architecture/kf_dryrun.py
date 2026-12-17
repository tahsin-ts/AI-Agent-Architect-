# Dry run of select_keyframes on 8 tiny frames of 4 pixels, 4 histogram bins.
# fps = 1 here, so a gap in frames equals a gap in seconds.
import numpy as np

frames = [[10, 12, 11, 13], [11, 12, 10, 14], [200, 210, 205, 199], [201, 209, 204, 200],
          [202, 208, 206, 201], [203, 207, 205, 202], [90, 95, 100, 92], [91, 94, 99, 93]]
THRESH, MIN_GAP, MAX_GAP = 0.15, 1, 3

def hist(f):
    return np.histogram(f, 4, (0, 256))[0] / len(f)

keys, prev = [0], hist(frames[0])
print(f"{'i':>2} {'histogram':<20} {'d':>5} {'gap':>4}  decision")
print(f"{0:>2} {str(prev):<20} {'-':>5} {'-':>4}  keep (first frame)")
for i in range(1, len(frames)):
    h = hist(frames[i])
    d = 0.5 * np.abs(h - prev).sum()
    prev = h
    gap = i - keys[-1]
    if d > THRESH and gap >= MIN_GAP:
        why = "keep (cut)"
    elif gap >= MAX_GAP:
        why = "keep (max gap)"
    else:
        why = "skip"
    if why != "skip":
        keys.append(i)
    print(f"{i:>2} {str(h):<20} {d:>5.2f} {gap:>4}  {why}")
print("keyframes:", keys)
