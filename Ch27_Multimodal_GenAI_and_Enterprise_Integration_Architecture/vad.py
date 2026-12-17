# Send speech, not silence, to ASR: energy-based voice activity detection,
# then merge short pauses and split long segments for parallel ASR calls.
import wave
import numpy as np

SR = 16_000
TRUTH = [(1.5, 9.0), (9.2, 15.0), (19.0, 60.0), (66.0, 71.5), (80.0, 84.0)]  # speech (s)

def make_voice_note(path, seconds=90, seed=3):
    rng = np.random.default_rng(seed)
    t = np.arange(seconds * SR) / SR
    x = rng.normal(0, 0.004, t.size)                    # room noise
    for t0, t1 in TRUTH:
        m = (t >= t0) & (t < t1)
        f0 = rng.uniform(110, 210)                      # voice pitch
        env = 0.6 + 0.4 * np.sin(2 * np.pi * 4 * t[m])  # ~4 syllables per second
        voice = sum(np.sin(2 * np.pi * f0 * k * t[m]) / k for k in range(1, 6))
        x[m] += 0.12 * env * voice
    with wave.open(path, "wb") as w:                    # 16-bit mono PCM
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())

def read_wav(path):
    with wave.open(path, "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768.0

def vad(x, frame_s=0.03, margin_db=15, min_gap_s=0.35, min_len_s=0.25, pad_s=0.1):
    n = int(frame_s * SR)
    frames = x[: len(x) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-10)
    voiced = db > np.percentile(db, 10) + margin_db     # noise floor + margin
    segs, start = [], None
    for i, v in enumerate(np.append(voiced, False)):   # runs of voiced frames
        if v and start is None:
            start = i
        elif not v and start is not None:
            segs.append([start * frame_s, i * frame_s]); start = None
    merged = []
    for s in segs:                                      # LC 56 Merge Intervals
        if merged and s[0] - merged[-1][1] < min_gap_s:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    dur = len(x) / SR
    return [(max(0, a - pad_s), min(dur, b + pad_s))
            for a, b in merged if b - a >= min_len_s]

def split(segs, max_s=30.0, overlap_s=1.0):
    chunks = []
    for a, b in segs:
        while b - a > max_s:
            chunks.append((a, a + max_s)); a += max_s - overlap_s
        chunks.append((a, b))
    return chunks

def covered(truth, segs, step=0.01):
    grid = np.arange(0, 90, step)
    inside = lambda iv: np.any([(grid >= a) & (grid < b) for a, b in iv], axis=0)
    t = inside(truth)
    return (t & inside(segs)).sum() / t.sum()

if __name__ == "__main__":
    make_voice_note("note.wav")
    x = read_wav("note.wav")
    segs = vad(x)
    chunks = split(segs)
    asr = lambda s: 0.30 + 0.05 * s                     # MOCK ASR latency (s)
    print(f"Voice note: {len(x) / SR:.0f} s, true speech "
          f"{sum(b - a for a, b in TRUTH):.1f} s in {len(TRUTH)} turns")
    print("VAD segments:", " ".join(f"[{a:.2f}-{b:.2f}]" for a, b in segs))
    print("ASR chunks:  ", " ".join(f"[{a:.2f}-{b:.2f}]" for a, b in chunks))
    print(f"Speech recall: {100 * covered(TRUTH, segs):.2f}%")
    sent = sum(b - a for a, b in chunks)
    print(f"Audio sent to ASR: {sent:.1f} s of {len(x) / SR:.0f} s "
          f"({100 * sent / (len(x) / SR):.0f}%) in {len(chunks)} calls")
    print(f"ASR time, one file: {asr(len(x) / SR):.2f} s | chunks in parallel: "
          f"{max(asr(b - a) for a, b in chunks):.2f} s")
