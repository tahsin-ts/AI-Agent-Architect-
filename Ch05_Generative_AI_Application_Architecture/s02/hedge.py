# Alternative: hedged requests instead of breaker and fallback.
# Ask the primary; if it errors, or has not answered after `hedge` s,
# ask the backup too and take whichever answer arrives first.
from adapters import ADAPTERS, Retryable, Fatal
from gateway import ROUTES, PRICE, Quota

HEDGE = {"support_chat": 5.9, "trip_planner": 5.9,
         "email_triage": 3.0}    # each model's p90 latency, seconds

class HedgedGateway:
    def __init__(self, sdks, rpm=150):
        self.sdks, self.quota, self.log = sdks, Quota(rpm), []

    def _try(self, provider, model, messages, max_tokens, at):
        try:
            r = ADAPTERS[provider](self.sdks[provider], model,
                                   messages, max_tokens, at)
        except (Retryable, Fatal):
            return None
        p_in, p_out = PRICE[model]
        cost = (r.tokens_in * p_in + r.tokens_out * p_out) / 1e6
        return at + r.latency_s, cost, provider   # (done at, $, who)

    def call(self, feature, tenant, messages, max_tokens, now):
        if not self.quota.take(tenant, now):
            return self._log(feature, tenant, now, now, "quota", 0.0)
        chain = ROUTES[feature]["chain"]
        first = self._try(*chain[0], messages, max_tokens, now)
        late = first is None or first[0] - now > HEDGE.get(
            feature, float("inf"))
        if not late or len(chain) == 1:
            if first is None:
                return self._log(feature, tenant, now, now, "error", 0)
            return self._log(feature, tenant, now, first[0], "ok",
                             first[1], first[2])
        at = now if first is None else now + HEDGE[feature]
        second = self._try(*chain[1], messages, max_tokens, at)
        done = [x for x in (first, second) if x]
        if not done:
            return self._log(feature, tenant, now, at, "error", 0)
        win = min(done)                  # the first answer wins,
        cost = sum(x[1] for x in done)   # but both calls are billed
        return self._log(feature, tenant, now, win[0], "ok", cost,
                         win[2])

    def _log(self, feature, tenant, start, end, outcome, cost,
             provider=None):
        rec = {"t": start, "feature": feature, "tenant": tenant,
               "outcome": outcome, "provider": provider,
               "cost_usd": cost, "latency_s": end - start}
        self.log.append(rec)
        return rec
