# Tests for the scenario code: keyframes, VAD, photo dedup, orchestrator, cost.
import asyncio, subprocess
import numpy as np
import keyframes as K, vad as V, orchestrator as O, cost as C

passed = 0
def check(name, ok):
    global passed
    print(("PASS " if ok else "FAIL ") + name)
    passed += ok

# 1-3. video: keyframes cover every scene; uniform 2 fps misses the label
frames, scene = K.make_video()
keys = K.select_keyframes(frames)
check("keyframes cover 6 of 6 scenes with at most 12 frames",
      len(set(scene[keys])) == 6 and len(keys) <= 12)
check("uniform 2 fps misses the 0.4 s label scene",
      4 not in set(scene[K.uniform(len(frames), 2)]))
still = np.repeat(frames[:1], 25 * K.FPS, axis=0)         # 25 s, nothing changes
check("static video: one keyframe every 10 s (0, 10, 20 s)",
      [k / K.FPS for k in K.select_keyframes(still)] == [0.0, 10.0, 20.0])

# 4-6. audio: all speech kept, silence dropped, chunks bounded
V.make_voice_note("note.wav")
segs = V.vad(V.read_wav("note.wav"))
chunks = V.split(segs)
check("VAD keeps at least 99% of true speech", V.covered(V.TRUTH, segs) >= 0.99)
check("0.2 s pause merged: 5 speech turns -> 4 segments", len(segs) == 4)
check("no chunk over 30 s; split pieces overlap by 1 s",
      max(b - a for a, b in chunks) <= 30 + 1e-9
      and abs(chunks[1][1] - chunks[2][0] - 1.0) < 1e-9)

# 7. photos: exact and near duplicates skipped
out = subprocess.run(["python3", "images.py"], capture_output=True, text=True).stdout
check("photos: SHA-256 and dHash duplicates skipped, 6 of 8 unique",
      "same SHA-256" in out and "dHash distance" in out and "Unique photos: 6 of 8" in out)

# 8-9. orchestrator: fast analysis, retry reuses the generation job
async def run():
    frames_n = len(K.uniform(len(frames), 2))
    L = {"payload_mb": 43.5, "raw_mb": 32.6, "audio_s": 90.0, "photos": 8,
         "frames_2fps": frames_n, "keyframes": len(keys), "chunks": chunks,
         "unique_photos": 6, "media_refs": ["a", "b"]}
    t_old = await O.old_path(O.MockServices(), L)
    svc = O.MockServices()
    t_new, job = await O.new_path(svc, L)
    await O.JOBS[job]
    _, job2 = await O.new_path(svc, L)
    return t_old, t_new, job == job2, svc.calls["gen"]
t_old, t_new, same, gens = asyncio.run(run())
check("new analysis under 8 s and 10x faster than old", t_new < 8 and t_old / t_new > 10)
check("retry reuses the generation job: still 4 generate calls", same and gens == 4)

# 10. cost: the closed-form latency matches the dry run
check("cost: 60 s video, old 40.49 s, new 2.65 s",
      round(C.old_latency(60), 2) == 40.49 and round(C.new_latency(60), 2) == 2.65)

print(f"{passed} of 10 passed")
