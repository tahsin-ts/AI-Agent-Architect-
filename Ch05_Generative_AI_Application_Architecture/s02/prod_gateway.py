# Q5: the production gateway. Same routes, prices and log as Q3,
# plus the five fixes the incidents in Step 5.5 asked for.
import random
from adapters import ADAPTERS, Fatal, Retryable
from resilience import Breaker, backoff
from gateway import ROUTES, PRICE

RPM = {"nimbus": 700, "corvid": 600}   # providers' limits [D]
RESERVE = 0.7         # fallback share kept back for support chat
FIRST = {"support_chat"}      # may always use a fallback provider

class TokenQuota:
    """Fix 5: a bucket per tenant counted in tokens, not calls."""
    def __init__(self, tpm=60_000, burst=60_000):
        self.rate, self.burst, self.b = tpm / 60, burst, {}

    def take(self, tenant, tokens, now):
        left, last = self.b.get(tenant, (self.burst, now))
        left = min(self.burst, left + (now - last) * self.rate)
        ok = left >= tokens
        self.b[tenant] = (left - tokens if ok else left, now)
        return ok

class ProdGateway:
    def __init__(self, sdks, seed=7, ttl=600.0):
        self.sdks, self.rng, self.ttl = sdks, random.Random(seed), ttl
        self.breakers = {p: Breaker() for p in sdks}
        self.quota, self.used, self.gone = TokenQuota(), {}, set()
        self.done, self.log, self.queue, self.alerts = {}, [], [], []

    def call(self, feature, tenant, messages, max_tokens, now,
             key=None):
        hit = self.done.get(key)                 # fix 2: idempotency
        if hit and now - hit["t"] < self.ttl:
            return self._log(feature, tenant, now,
                             max(now, hit["end"]), "replayed", 0,
                             hit["provider"], key)
        est = sum(len(m["content"]) for m in messages) // 4
        if not self.quota.take(tenant, est + max_tokens, now):
            return self._log(feature, tenant, now, now, "quota", 0)
        route, t, tries = ROUTES[feature], now, 0
        for i, (provider, model) in enumerate(route["chain"]):
            if (provider, model) in self.gone:
                continue
            if i and not self._may_fall_back(feature, provider, t):
                break                            # fix 3: reserve
            r, t, n = self._attempts(feature, provider, model,
                                     messages, max_tokens, now, t)
            tries += n
            if r == "bad_request":               # no provider will help
                return self._log(feature, tenant, now, t, "error",
                                 tries)
            if r == "model_gone":                # fix 4: next model
                self.gone.add((provider, model))
                self.alerts.append((round(t, 1), provider, model))
                continue
            if r:
                p_in, p_out = PRICE[model]
                cost = (r.tokens_in * p_in + r.tokens_out * p_out) / 1e6
                rec = self._log(feature, tenant, now, t + r.latency_s,
                                "ok", tries, provider, key, r, cost)
                if key:
                    self.done[key] = {**rec, "end": t + r.latency_s}
                return rec
        if route.get("on_fail") == "queue":
            self.queue.append((now, feature, tenant, messages))
            return self._log(feature, tenant, now, t, "queued", tries)
        return self._log(feature, tenant, now, t, "error", tries)

    def _attempts(self, feature, provider, model, messages, max_tokens,
                  now, t, tries=2):
        deadline = ROUTES[feature]["deadline"]
        br = self.breakers[provider]
        for attempt in range(tries):
            left = deadline - (t - now)
            if not br.allow(t) or left <= 0:
                return None, t, attempt
            self._count(provider, t)
            try:                                 # fix 1: timeout
                r = ADAPTERS[provider](self.sdks[provider], model,
                                       messages, max_tokens, t, left)
            except Retryable as e:
                br.failure(t + e.elapsed)
                t += e.elapsed + backoff(attempt, self.rng)
                continue
            except Fatal as e:
                gone = e.scope == "model"
                return ("model_gone" if gone else "bad_request",
                        t, attempt + 1)
            br.success(t)
            return r, t, attempt + 1
        return None, t, tries

    def _count(self, provider, t):
        k = (provider, int(t // 60))
        self.used[k] = self.used.get(k, 0) + 1

    def _may_fall_back(self, feature, provider, t):
        used = self.used.get((provider, int(t // 60)), 0)
        return feature in FIRST or used < RESERVE * RPM[provider]

    def _log(self, feature, tenant, start, end, outcome, tries,
             provider=None, key=None, r=None, cost=0.0):
        rec = {"t": round(start, 2), "feature": feature,
               "tenant": tenant, "outcome": outcome,
               "provider": provider, "tries": tries, "key": key,
               "tokens_in": r.tokens_in if r else 0,
               "tokens_out": r.tokens_out if r else 0,
               "cost_usd": round(cost, 6),
               "latency_s": round(end - start, 2)}
        self.log.append(rec)
        return rec

