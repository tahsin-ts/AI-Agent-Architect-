# Which video frames should reach the vision model?
# A synthetic 60-second seller video, 30 fps, six scenes. Scene 5 is a
# 0.4-second close-up of the serial-number label.
import numpy as np

FPS, H, W = 30, 48, 64
SCENES = [(0.0, 9.0), (9.0, 17.0), (17.0, 19.5),
          (19.5, 34.6), (34.6, 35.0), (35.0, 60.0)]   # (start s, end s)

def make_video(seed=7):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W]
    frames, scene_of = [], []
    for s, (t0, t1) in enumerate(SCENES):
        base = rng.uniform(30, 220)                  # each scene: own brightness
        tex = rng.uniform(10, 60)                    # and own texture strength
        for i in range(round(t0 * FPS), round(t1 * FPS)):
            shift = i // 6                           # slow camera motion
            img = base + tex * np.sin((xx + shift) / (3 + s)) * np.cos(yy / (4 + s))
            img += rng.normal(0, 3, (H, W))          # sensor noise
            frames.append(np.clip(img, 0, 255).astype(np.uint8))
            scene_of.append(s)
    return np.stack(frames), np.array(scene_of)

def hist(frame, bins=32):
    return np.histogram(frame, bins, (0, 256))[0] / frame.size

def select_keyframes(frames, fps=FPS, threshold=0.15, min_gap_s=0.2, max_gap_s=10.0):
    keys, prev = [0], hist(frames[0])
    for i in range(1, len(frames)):
        h = hist(frames[i])
        d = 0.5 * np.abs(h - prev).sum()             # histogram distance in [0, 1]
        prev = h
        gap = (i - keys[-1]) / fps
        if (d > threshold and gap >= min_gap_s) or gap >= max_gap_s:
            keys.append(i)
    return keys

def uniform(n_frames, fps_out, fps=FPS):
    return list(range(0, n_frames, round(fps / fps_out)))

def vlm_seconds(n_frames, batch=8):                 # MOCK latency model, sequential calls
    calls = -(-n_frames // batch)
    return calls, sum(0.40 + 0.08 * min(batch, n_frames - c * batch) for c in range(calls))

if __name__ == "__main__":
    frames, scene_of = make_video()
    print(f"Video: {len(frames)} frames, {len(frames) / FPS:.0f} s, {len(SCENES)} scenes")
    plans = [("uniform 2 fps (current)", uniform(len(frames), 2)),
             ("uniform 1 fps", uniform(len(frames), 1)),
             ("uniform 0.5 fps", uniform(len(frames), 0.5)),
             ("scene-change keyframes", select_keyframes(frames))]
    print(f"{'strategy':<24}{'frames':>7}{'calls':>6}{'VLM s':>7}  scenes  label")
    for name, idx in plans:
        seen = set(scene_of[idx])
        calls, secs = vlm_seconds(len(idx))
        print(f"{name:<24}{len(idx):>7}{calls:>6}{secs:>7.2f}  {len(seen)} of 6  "
              f"{'yes' if 4 in seen else 'MISSED'}")
    keys = select_keyframes(frames)
    print("\nKeyframes (s):", " ".join(f"{k / FPS:.2f}" for k in keys))
