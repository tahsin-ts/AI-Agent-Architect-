# Simulated request log for the legacy /listing/analyse endpoint:
# 5,000 requests, seconds spent in each stage. The pattern is invented.
import math, sqlite3
import numpy as np

rng = np.random.default_rng(27)
jit = lambda: rng.lognormal(0, 0.15)              # +-15% service noise
db = sqlite3.connect("listings.db")
db.executescript("""
DROP TABLE IF EXISTS requests; DROP TABLE IF EXISTS stage_log;
CREATE TABLE requests (request_id INT PRIMARY KEY, video_s REAL, audio_s REAL,
                       photos INT, payload_mb REAL);
CREATE TABLE stage_log (request_id INT REFERENCES requests, stage TEXT,
                        seconds REAL, PRIMARY KEY (request_id, stage));
""")
for r in range(1, 5001):
    video = rng.uniform(10, 60) if rng.random() < 0.85 else 0.0
    audio = float(np.clip(rng.lognormal(math.log(70), 0.5), 10, 180)) if rng.random() < 0.7 else 0.0
    photos = int(rng.integers(1, 9))
    raw_mb = 0.2 * video + 2.4 * photos + 0.032 * audio
    payload = raw_mb * 4 / 3                          # base64 inflates by a third
    frames = round(2 * video)                         # uniform 2 fps
    calls = [min(8, frames - 8 * c) for c in range(math.ceil(frames / 8))]
    stages = {
        "1 decode base64": 0.02 * payload * jit(),
        "2 video frames":  sum(0.40 + 0.08 * b for b in calls) * jit(),
        "3 audio asr":     (0.30 + 0.05 * audio) * jit() if audio else 0.0,
        "4 photo vlm":     photos * 0.48 * jit(),
        "5 generate x4":   4 * 3.4 * jit() + rng.exponential(1.5),   # GPU queue wait
        "6 blob write":    0.03 * raw_mb * jit(),
    }
    db.execute("INSERT INTO requests VALUES (?,?,?,?,?)", (r, video, audio, photos, payload))
    db.executemany("INSERT INTO stage_log VALUES (?,?,?)",
                   [(r, s, round(v, 3)) for s, v in stages.items()])
db.commit()
print(db.execute("SELECT COUNT(*), ROUND(AVG(payload_mb), 1) FROM requests").fetchone())
