# Q3: the model gateway. A quota per tenant, a route per feature,
# fallback for interactive features, a queue for batch work, a log.
import random
from adapters import ADAPTERS, Fatal
from resilience import Breaker, call_with_retry

ROUTES = {   # feature -> deadline (s), ordered (provider, model) chain
    "support_chat": {"deadline": 8, "chain": [
        ("nimbus", "nimbus-large"), ("corvid", "corvid-pro")]},
    "trip_planner": {"deadline": 20, "chain": [
        ("nimbus", "nimbus-large"), ("corvid", "corvid-pro")]},
    "email_triage": {"deadline": 4, "chain": [
        ("nimbus", "nimbus-mini"), ("corvid", "corvid-flash")]},
    "review_summary": {"deadline": 60, "on_fail": "queue", "chain": [
        ("nimbus", "nimbus-mini")]},
}
PRICE = {"nimbus-large": (2.5, 10.0), "nimbus-mini": (0.15, 0.6),
         "corvid-pro": (3.0, 12.0),
         "corvid-flash": (0.2, 0.8)}       # $ per 1M tokens in, out [A]

class Quota:
    """Token bucket per tenant: `rpm` a minute, bursts up to `burst`."""
    def __init__(self, rpm=150, burst=30):
        self.rate, self.burst, self.b = rpm / 60, burst, {}

    def take(self, tenant, now):
        left, last = self.b.get(tenant, (self.burst, now))
        left = min(self.burst, left + (now - last) * self.rate)
        ok = left >= 1
        self.b[tenant] = (left - 1 if ok else left, now)
        return ok

class Gateway:
    def __init__(self, sdks, seed=7, rpm=150):
        self.sdks, self.rng = sdks, random.Random(seed)
        self.breakers = {p: Breaker() for p in sdks}
        self.quota, self.log, self.queue = Quota(rpm), [], []

    def call(self, feature, tenant, messages, max_tokens, now):
        route, t, tries = ROUTES[feature], now, 0
        if not self.quota.take(tenant, now):
            return self._log(feature, tenant, now, now, "quota", 0)
        for provider, model in route["chain"]:
            fn = lambda at: ADAPTERS[provider](
                self.sdks[provider], model, messages, max_tokens, at)
            try:
                left = route["deadline"] - (t - now)
                r, t, n = call_with_retry(fn, self.breakers[provider],
                                          t, left, self.rng)
            except Fatal as e:
                return self._log(feature, tenant, now, t, "error",
                                 tries + 1, error=str(e))
            tries += n
            if r:
                p_in, p_out = PRICE[model]
                cost = (r.tokens_in * p_in + r.tokens_out * p_out) / 1e6
                return self._log(feature, tenant, now, t + r.latency_s,
                                 "ok", tries, provider, model, r, cost)
        if route.get("on_fail") == "queue":
            self.queue.append((now, feature, tenant, messages))
            return self._log(feature, tenant, now, t, "queued", tries)
        return self._log(feature, tenant, now, t, "error", tries)

    def _log(self, feature, tenant, start, end, outcome, tries,
             provider=None, model=None, r=None, cost=0.0, error=None):
        rec = {"t": round(start, 2), "feature": feature,
               "tenant": tenant, "outcome": outcome,
               "provider": provider, "model": model, "tries": tries,
               "tokens_in": r.tokens_in if r else 0,
               "tokens_out": r.tokens_out if r else 0,
               "cost_usd": round(cost, 6),
               "latency_s": round(end - start, 2), "error": error}
        self.log.append(rec)
        return rec
