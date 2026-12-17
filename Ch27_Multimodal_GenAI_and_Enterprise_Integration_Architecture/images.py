# Photos: skip duplicates before the vision model, and resize what is left.
# 8 synthetic 4,000 x 3,000 photos: #6 is a byte-identical re-upload of #2,
# #7 is #3 re-saved smaller at a lower JPEG quality (a near duplicate).
import hashlib, io, math
import numpy as np
from PIL import Image, ImageDraw

def photo(seed):
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (4000, 3000), tuple(int(c) for c in rng.integers(40, 220, 3)))
    d = ImageDraw.Draw(img)
    for _ in range(12):
        x, y = rng.integers(0, 3600), rng.integers(0, 2600)
        d.ellipse([x, y, x + rng.integers(200, 900), y + rng.integers(200, 900)],
                  fill=tuple(int(c) for c in rng.integers(0, 255, 3)))
    return img

def jpeg(img, q=90):
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=q); return buf.getvalue()

def dhash(data, size=8):
    g = np.asarray(Image.open(io.BytesIO(data)).convert("L")
                   .resize((size + 1, size), Image.BILINEAR), dtype=np.int16)
    return (g[:, 1:] > g[:, :-1]).flatten()

def vlm_tokens(w, h, tile=512):          # ASSUMED tile-based image token count
    return 85 + 170 * math.ceil(w / tile) * math.ceil(h / tile)

def fit(w, h, max_side=1024):
    s = min(1.0, max_side / max(w, h)); return round(w * s), round(h * s)

uploads = [jpeg(photo(s)) for s in range(6)]
uploads.append(uploads[2])                                         # exact re-upload
uploads.append(jpeg(Image.open(io.BytesIO(uploads[3])).resize((3200, 2400)), q=70))

seen_sha, kept_hash, unique = set(), [], []
for i, data in enumerate(uploads):
    sha = hashlib.sha256(data).hexdigest()
    h = dhash(data)
    near = min((int(np.count_nonzero(h != k)) for k in kept_hash), default=64)
    if sha in seen_sha:
        verdict = "skip: same SHA-256"
    elif near <= 6:
        verdict = f"skip: dHash distance {near} to a kept photo"
    else:
        verdict = "send"; unique.append(i); kept_hash.append(h)
    seen_sha.add(sha)
    print(f"photo {i}  {len(data) / 1e6:4.2f} MB  sha {sha[:10]}  {verdict}")

w, h = 4000, 3000
fw, fh = fit(w, h)
print(f"\nUnique photos: {len(unique)} of {len(uploads)}")
print(f"Tokens per photo: {vlm_tokens(w, h):,} at {w}x{h} -> {vlm_tokens(fw, fh):,} at {fw}x{fh}")
print(f"Image tokens per listing: {len(uploads) * vlm_tokens(w, h):,} -> "
      f"{len(unique) * vlm_tokens(fw, fh):,}")
