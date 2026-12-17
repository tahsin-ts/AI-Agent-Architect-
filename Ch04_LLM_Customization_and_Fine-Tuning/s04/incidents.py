# Step 5.5: five incidents from the first month of serving 40 tenants from one base, replayed on the first
# server (tenant from a header, 8 slots, no checks) and on prod_server.AdapterServer. Adapter arrays are small
# stand-ins (64 wide); their sizes in MB are the real ones for an 8B model (memory.py): r=16 84 MB, r=64 336 MB.
import asyncio, hashlib, io
from collections import OrderedDict
import numpy as np
from prod_server import AdapterServer

D, GPU_FREE_MB = 64, 1000
MB = {16: 84, 64: 336}
rng = np.random.default_rng(55)
W = rng.normal(0, 1 / np.sqrt(D), (D, D))

def blob(A, B):          # raw float32, like a safetensors body: no checksum inside the file
    return np.concatenate([A.ravel(), B.ravel()]).astype(np.float32).tobytes()

def unpack(b, r):
    v = np.frombuffer(b, np.float32); return v[:r * D].reshape(r, D), v[r * D:].reshape(D, r)

def fleet(ranks=None):
    store, reg, tokens = {}, {}, {}
    for i in range(40):
        t, r = f"T{i:02d}", (ranks or {}).get(i, 16)
        b = blob(rng.normal(0, .02, (r, D)), rng.normal(0, .02, (D, r)))
        store[i] = (b, {"tenant": t, "base_hash": "b2", "sha256": hashlib.sha256(b).hexdigest(), "size_mb": MB[r],
                         "rank": r})
        reg[t], tokens[f"tok-{t}"] = i, t
    return store, reg, tokens

class FirstServer:
    """Before the incidents: tenant from the X-Tenant header, 8 slots counted (not MB), no checks."""
    def __init__(self, store, reg, slots=8):
        self.store, self.reg, self.slots, self.cache, self.loads = store, reg, slots, OrderedDict(), 0
    async def get(self, tenant):
        aid = self.reg[tenant]
        if aid not in self.cache:
            self.loads += 1; await asyncio.sleep(0.02)
            b, meta = self.store[aid]
            self.cache[aid] = (*unpack(b, meta["rank"]), meta["size_mb"])
            if len(self.cache) > self.slots: self.cache.popitem(last=False)
        self.cache.move_to_end(aid); return aid
    def mb(self): return sum(v[2] for v in self.cache.values())
    async def handle(self, batch):
        aids = [await self.get(r["hdr"]) for r in batch]
        if self.mb() > GPU_FREE_MB: raise MemoryError(f"CUDA out of memory ({self.mb()} MB of adapters)")
        return [r["x"] @ W.T + 2 * (r["x"] @ self.cache[a][0].T) @ self.cache[a][1].T for r, a in zip(batch, aids)]

def req(t, hdr=None):
    return {"token": f"tok-{t}", "hdr": hdr or t, "x": rng.normal(0, 1, (1, D))}

async def both(name, store, reg, tokens, batch, note=None, pinned=()):
    print(f"== {name}")
    first, prod = FirstServer(store, reg), AdapterServer("b2", W, store, tokens, reg, GPU_FREE_MB, pinned)
    try:
        if note == "herd":
            await asyncio.gather(*[first.handle([b]) for b in batch])
        else:
            y = await first.handle(batch)
            if note == "spoof":
                print(f"   first: served adapter {first.reg[batch[0]['hdr']]} (T00) to a T07 user")
            elif note == "corrupt":
                print(f"   first: largest output value {np.abs(y[0]).max():.2e} (normal: under 10)")
            else: print(f"   first: ok, adapters in memory {first.mb()} MB")
        print(f"   first: loads {first.loads}")
    except Exception as e:
        print(f"   first: FAILED, whole batch lost: {type(e).__name__}: {e}")
    if note == "herd":
        await asyncio.gather(*[prod.handle([{k: v for k, v in b.items() if k != 'hdr'}]) for b in batch])
        print(f"   prod: loads {prod.loads}")
        return
    out = await prod.handle(batch)
    hows = {}
    for _, h in out: hows[h] = hows.get(h, 0) + 1
    print(f"   prod: {hows}; loads {prod.loads}; adapters in memory {sum(v[2] for v in prod.cache.values())} MB")
    if note == "spoof": print(f"   prod: served adapter {prod.registry[prod.tokens['tok-T07']]} (T07's own)")

async def main():
    s, g, t = fleet()
    await both("1 header says T00, token is T07's", s, g, t, [req("T07", hdr="T00")], "spoof")
    s, g, t = fleet()
    b, meta = s[3]; bad = bytearray(b); bad[-200:-120] = b"\x7f\x7f\x7f\x7e" * 20; s[3] = (bytes(bad), meta)
    await both("2 T03's new adapter file corrupted in upload", s, g, t, [req("T03")], "corrupt")
    s, g, t = fleet({0: 64, 1: 64, 2: 64})
    await both("3 three big tenants move to r=64 (336 MB each)", s, g, t, [req(f"T{i:02d}") for i in range(8)])
    s, g, t = fleet()
    await both("4 deploy: 200 requests for cold T09 at once", s, g, t, [req("T09") for _ in range(200)], "herd")
    s, g, t = fleet()
    await both("5 one batch with 12 tenants (8 slots)", s, g, t, [req(f"T{i:02d}") for i in range(12)])

asyncio.run(main())
