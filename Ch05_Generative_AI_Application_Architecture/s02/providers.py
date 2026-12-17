# Two mock LLM providers with different SDK shapes. No network and no model: replies are canned,
# and latency, limits, outages, slow periods and retired models follow a fixed schedule on a
# simulated clock, so an hour of traffic runs in a second or two.
import random

class NimbusError(Exception):            # provider A raises HTTP-style status codes
    def __init__(self, status, reason=""):
        super().__init__(f"{status} {reason}"); self.status, self.reason = status, reason

class CorvidError(Exception):            # provider B raises string codes
    def __init__(self, code):
        super().__init__(code); self.code = code

class ProviderTimeout(Exception):        # the SDK gave up waiting after `elapsed` seconds
    def __init__(self, elapsed):
        super().__init__(f"timeout after {elapsed:.1f}s"); self.elapsed = elapsed

CTX = {"nimbus-large": 16000, "nimbus-mini": 8000, "corvid-pro": 32000, "corvid-flash": 16000}

class _Base:
    def __init__(self, seed, outage=None, slow=None, retired=None):
        self.rng, self.outage, self.slow = random.Random(seed), outage, slow
        self.retired = retired or {}
        self.per_min, self.tok_min, self.calls = {}, {}, []

    def _admit(self, model, t_in, max_tokens, now):
        """Counts the call and returns (tokens_out, latency) or raises a provider error code."""
        m = int(now // 60)
        self.per_min[m] = self.per_min.get(m, 0) + 1
        self.calls.append((now, model))
        if self.outage and self.outage[0] <= now < self.outage[1]:
            return "down"
        if model in self.retired and now >= self.retired[model]:
            return "gone"
        if t_in > CTX[model]:
            return "too_long"
        t_out = min(max_tokens, self.OUT0 + self.rng.randint(0, self.OUTR))
        self.tok_min[m] = self.tok_min.get(m, 0) + t_in + t_out
        if self.per_min[m] > self.RPM or self.tok_min[m] > self.TPM:
            return "limit"
        fast = "mini" in model or "flash" in model
        lat = self.LAT0 + t_out * (self.FAST if fast else self.SLOW)
        if self.slow and self.slow[0] <= now < self.slow[1]:
            lat += 30.0                              # the provider hangs: no error, just slow
        return t_out, lat

class Nimbus(_Base):
    """Provider A: chat API, messages in, choices out. 700 requests and 400k tokens a minute."""
    name, RPM, TPM, LAT0, FAST, SLOW, OUT0, OUTR = "nimbus", 700, 400_000, 0.35, 0.012, 0.025, 80, 160
    def __init__(self, seed=1, outage=(900, 1800), slow=None, retired=None):
        super().__init__(seed, outage, slow, retired)
    def chat(self, model, messages, max_tokens, now, timeout=None):
        t_in = sum(len(x["content"]) for x in messages) // 4
        r = self._admit(model, t_in, max_tokens, now)
        if r == "down": raise NimbusError(503, "unavailable")
        if r == "gone": raise NimbusError(404, "model_not_found")
        if r == "too_long": raise NimbusError(400, "context_length_exceeded")
        if r == "limit": raise NimbusError(429, "rate_limited")
        t_out, lat = r
        if timeout is not None and lat > timeout:
            raise ProviderTimeout(timeout)
        return {"choices": [{"message": {"content": f"({model}) answer"}}],
                "usage": {"prompt_tokens": t_in, "completion_tokens": t_out}, "latency_s": lat}

class Corvid(_Base):
    """Provider B: generate API, system prompt as its own field. 600 requests and 300k tokens a minute."""
    name, RPM, TPM, LAT0, FAST, SLOW, OUT0, OUTR = "corvid", 600, 300_000, 0.45, 0.010, 0.028, 90, 170
    class Reply:
        def __init__(self, text, i, o, lat):
            self.text, self.input_tokens, self.output_tokens, self.latency_s = text, i, o, lat
    def __init__(self, seed=2, outage=None, slow=None, retired=None):
        super().__init__(seed, outage, slow, retired)
    def generate(self, model, system, prompt, max_output_tokens, now, timeout=None):
        if not prompt:
            raise CorvidError("INVALID_ARGUMENT")
        t_in = (len(system) + len(prompt)) // 4
        r = self._admit(model, t_in, max_output_tokens, now)
        if r == "down": raise CorvidError("UNAVAILABLE")
        if r == "gone": raise CorvidError("NOT_FOUND")
        if r == "too_long": raise CorvidError("INVALID_ARGUMENT")
        if r == "limit": raise CorvidError("RESOURCE_EXHAUSTED")
        t_out, lat = r
        if timeout is not None and lat > timeout:
            raise ProviderTimeout(timeout)
        return Corvid.Reply(f"({model}) answer", t_in, t_out, lat)
