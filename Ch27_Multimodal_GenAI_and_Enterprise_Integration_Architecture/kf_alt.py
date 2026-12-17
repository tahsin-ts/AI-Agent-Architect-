# Alternative: sample at a fixed 5 fps, then drop frames that look like the
# last kept frame (perceptual difference hash). Same synthetic video.
import numpy as np
from PIL import Image
from keyframes import make_video, FPS

def dhash(frame, size=8):
    small = np.asarray(Image.fromarray(frame).resize((size + 1, size), Image.BILINEAR),
                       dtype=np.int16)
    return (small[:, 1:] > small[:, :-1]).flatten()    # 64 bits: brighter than left?

def sample_and_dedup(frames, fps_out=5, max_bits=10):
    kept, last = [], None
    for i in range(0, len(frames), round(FPS / fps_out)):
        h = dhash(frames[i])
        if last is None or np.count_nonzero(h != last) > max_bits:
            kept.append(i)
            last = h
    return kept

frames, scene_of = make_video()
for bits in (6, 16, 24, 32):
    kept = sample_and_dedup(frames, max_bits=bits)
    seen = set(scene_of[kept])
    print(f"5 fps + dHash (>{bits:>2} bits differ): decoded {len(frames) // 6:>3}, "
          f"kept {len(kept):>3}, scenes {len(seen)} of 6, "
          f"label {'yes' if 4 in seen else 'MISSED'}")
