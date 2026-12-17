# Q5: the adapter server after five incidents (incidents.py). The
# tenant comes from the auth token, every file is checked before
# use, memory is budgeted in MB, one load per adapter at a time,
# and adapters in use by a batch cannot be evicted.
import asyncio, hashlib
from collections import OrderedDict
import numpy as np

class AdapterServer:
    def __init__(self, base_hash, W, store, tokens, registry,
                 budget_mb=1000, pinned=(), load_s=0.02):
        self.base_hash, self.W, self.store = base_hash, W, store
        self.tokens, self.registry = tokens, registry
        self.budget, self.pinned, self.load_s = budget_mb, \
            set(pinned), load_s
        self.cache = OrderedDict()       # adapter_id -> (A, B, mb)
        self.loading, self.inuse, self.bad = {}, {}, {}
        self.loads, self.events = 0, []

    def _check(self, aid, tenant):
        blob, meta = self.store[aid]
        if hashlib.sha256(blob).hexdigest() != meta["sha256"]:
            raise ValueError("checksum mismatch")
        if meta["tenant"] != tenant:
            raise ValueError("adapter of another tenant")
        if meta["base_hash"] != self.base_hash:
            raise ValueError("trained on another base")
        r, (o, i) = meta["rank"], self.W.shape
        v = np.frombuffer(blob, np.float32)
        if v.size != r * (i + o) or not np.isfinite(v).all():
            raise ValueError("bad size or values")
        A, B = v[:r * i].reshape(r, i), v[r * i:].reshape(o, r)
        return A, B, meta["size_mb"]

    def _evict(self, need):
        used = sum(mb for _, _, mb in self.cache.values())
        for aid in list(self.cache):
            if used + need <= self.budget:
                break
            if aid in self.pinned or self.inuse.get(aid):
                continue
            used -= self.cache.pop(aid)[2]
        return used + need <= self.budget

    async def get(self, tenant):
        aid = self.registry[tenant]
        if aid in self.bad:                # do not retry a bad file
            raise ValueError(self.bad[aid])
        if aid in self.cache:
            self.cache.move_to_end(aid)
            return aid
        if aid not in self.loading:        # single flight
            self.loading[aid] = asyncio.ensure_future(
                self._load(aid, tenant))
        try:
            return await self.loading[aid]
        finally:
            self.loading.pop(aid, None)

    async def _load(self, aid, tenant):
        self.loads += 1
        await asyncio.sleep(self.load_s)   # read from object store
        try:
            A, B, mb = self._check(aid, tenant)
        except ValueError as e:
            self.bad[aid] = str(e)
            raise
        if not self._evict(mb):
            raise MemoryError("over budget even after eviction")
        self.cache[aid] = (A, B, mb)
        return aid

    async def handle(self, batch, scale=2.0):
        """batch: [{"token", "x"}] -> [(y, how)]. A failed adapter
        falls back to the base, never to another tenant's. When
        memory is full, the rows so far run first (a sub-batch)."""
        out, pending = [None] * len(batch), []

        def flush():
            for i, aid in pending:
                x = batch[i]["x"]
                y = x @ self.W.T
                if aid is not None:
                    A, B, _ = self.cache[aid]
                    y = y + scale * (x @ A.T) @ B.T
                    self.inuse[aid] -= 1
                out[i] = (y, "adapter" if aid is not None
                          else out[i][1])
            pending.clear()

        for i, r in enumerate(batch):
            tenant = self.tokens.get(r["token"])
            if tenant is None:
                out[i] = (None, "rejected: unknown token")
                continue
            for attempt in (1, 2):
                try:
                    aid = await self.get(tenant)
                    self.inuse[aid] = self.inuse.get(aid, 0) + 1
                    break
                except MemoryError as e:
                    if attempt == 1 and pending:
                        flush()          # free this sub-batch
                        continue
                    aid, out[i] = None, (None, f"base: {e}")
                    break
                except (ValueError, KeyError) as e:
                    self.events.append((tenant, str(e)))
                    aid, out[i] = None, (None, f"base: {e}")
                    break
            pending.append((i, aid))
        flush()
        return out
