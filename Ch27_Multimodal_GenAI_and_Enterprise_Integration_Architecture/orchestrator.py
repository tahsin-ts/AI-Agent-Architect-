# One listing through the old synchronous path and the new asynchronous path.
# Model services are MOCKS that sleep for a modelled latency; 1 modelled second
# = 50 ms of real time. Every time printed below is measured with a clock.
import asyncio, hashlib, time
from keyframes import make_video, select_keyframes, uniform
from vad import make_voice_note, read_wav, vad, split

SCALE = 0.05

async def work(seconds):
    await asyncio.sleep(seconds * SCALE)

class MockServices:                                  # MOCK: no real models here
    def __init__(self, vlm_slots=4, asr_slots=4, gen_slots=2):
        self.vlm_slots = asyncio.Semaphore(vlm_slots)
        self.asr_slots = asyncio.Semaphore(asr_slots)
        self.gen_slots = asyncio.Semaphore(gen_slots)
        self.calls = {"vlm": 0, "asr": 0, "gen": 0}
    async def vlm(self, n_images):                   # vision-language model, batch
        async with self.vlm_slots:
            self.calls["vlm"] += 1; await work(0.40 + 0.08 * n_images)
    async def asr(self, audio_s):                    # speech recognition
        async with self.asr_slots:
            self.calls["asr"] += 1; await work(0.30 + 0.05 * audio_s)
    async def generate(self):                        # one image, diffusion model
        async with self.gen_slots:
            self.calls["gen"] += 1; await work(3.4)
    async def fuse(self):                            # text LLM writes the draft
        await work(0.8)

def batches(n, size=8):
    return [min(size, n - i) for i in range(0, n, size)]

async def old_path(svc, L):
    t0 = time.perf_counter()
    await work(0.02 * L["payload_mb"])               # decode the base64 JSON body
    for b in batches(L["frames_2fps"]):
        await svc.vlm(b)                             # one call after another
    await svc.asr(L["audio_s"])                      # whole note, silence included
    for _ in range(L["photos"]):
        await svc.vlm(1)
    await svc.fuse()
    for _ in range(4):
        await svc.generate()                         # client waits for all of it
    await work(0.03 * L["raw_mb"])                   # bytes into a database column
    return (time.perf_counter() - t0) / SCALE

JOBS = {}                                            # idempotency key -> job

async def generation_job(svc, t0):
    await asyncio.gather(*(svc.generate() for _ in range(4)))
    return (time.perf_counter() - t0) / SCALE

async def new_path(svc, L):
    t0 = time.perf_counter()
    await work(0.05)                                 # read object-store references
    key = hashlib.sha256("|".join(L["media_refs"]).encode()).hexdigest()[:12]
    if key not in JOBS:                              # a retry reuses the same job
        JOBS[key] = asyncio.create_task(generation_job(svc, t0))
    await asyncio.gather(*[svc.vlm(b) for b in batches(L["keyframes"])],
                         *[svc.asr(b - a) for a, b in L["chunks"]],
                         svc.vlm(L["unique_photos"]))
    await svc.fuse()
    return (time.perf_counter() - t0) / SCALE, key   # 200 OK + generation job id

async def main():
    frames, _ = make_video()
    make_voice_note("note.wav")
    L = {"payload_mb": 43.5, "raw_mb": 32.6, "audio_s": 90.0, "photos": 8,
         "frames_2fps": len(uniform(len(frames), 2)),
         "keyframes": len(select_keyframes(frames)),
         "chunks": split(vad(read_wav("note.wav"))),
         "unique_photos": 6,                         # from images.py
         "media_refs": ["s3://media/v/9f1c", "s3://media/a/77ab", "s3://media/p/0e42"]}
    print(f"Listing: 60 s video, 90 s voice note, 8 photos")

    old = MockServices()
    t = await old_path(old, L)
    print(f"OLD  sync : analysis + 4 images returned at {t:5.2f} s   calls {old.calls}")

    new = MockServices()
    t, job = await new_path(new, L)
    print(f"NEW  async: analysis returned at        {t:5.2f} s   job {job}")
    t_gen = await JOBS[job]
    print(f"            4 generated images ready at {t_gen:5.2f} s   calls {new.calls}")

    t, job2 = await new_path(new, L)                 # the app retries the request
    print(f"NEW  retry: analysis at {t:5.2f} s, job {job2}, "
          f"same job: {job2 == job}, generate calls now {new.calls['gen']}")

if __name__ == "__main__":
    asyncio.run(main())
