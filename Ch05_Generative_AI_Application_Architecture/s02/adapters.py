# Q1: provider abstraction. One request shape, one reply shape and
# one error vocabulary.
# Product code never imports a provider SDK; only these adapters do.
from dataclasses import dataclass
from providers import NimbusError, CorvidError, ProviderTimeout

@dataclass
class Reply:
    text: str
    tokens_in: int
    tokens_out: int
    latency_s: float

class Retryable(Exception):
    """Outage, overload or timeout: try again later, or elsewhere."""
    def __init__(self, msg, elapsed=0.0):
        super().__init__(msg); self.elapsed = elapsed

class Fatal(Exception):
    """Bad request. scope "request": no provider will help.
    scope "model": this model cannot serve it (retired, too long)."""
    def __init__(self, msg, scope="request"):
        super().__init__(msg); self.scope = scope

RETRY_HTTP = {429, 500, 502, 503, 504}
RETRY_CODES = {"UNAVAILABLE", "RESOURCE_EXHAUSTED", "DEADLINE_EXCEEDED"}

def nimbus_call(sdk, model, messages, max_tokens, now, timeout=None):
    try:
        r = sdk.chat(model, messages, max_tokens, now, timeout)
    except ProviderTimeout as e:
        raise Retryable("nimbus timeout", e.elapsed)
    except NimbusError as e:
        if e.status in RETRY_HTTP:
            raise Retryable(f"nimbus {e.status}")
        model_side = (e.status == 404
                      or e.reason.startswith("context"))
        raise Fatal(f"nimbus {e.status} {e.reason}",
                    "model" if model_side else "request")
    u = r["usage"]
    text = r["choices"][0]["message"]["content"]
    return Reply(text, u["prompt_tokens"], u["completion_tokens"],
                 r["latency_s"])

def corvid_call(sdk, model, messages, max_tokens, now, timeout=None):
    system = "\n".join(m["content"] for m in messages
                       if m["role"] == "system")
    turns = [f'{m["role"]}: {m["content"]}' for m in messages
             if m["role"] != "system"]
    try:
        r = sdk.generate(model, system, "\n".join(turns), max_tokens,
                         now, timeout)
    except ProviderTimeout as e:
        raise Retryable("corvid timeout", e.elapsed)
    except CorvidError as e:
        if e.code in RETRY_CODES:
            raise Retryable(f"corvid {e.code}")
        raise Fatal(f"corvid {e.code}",
                    "model" if e.code == "NOT_FOUND" else "request")
    return Reply(r.text, r.input_tokens, r.output_tokens, r.latency_s)

ADAPTERS = {"nimbus": nimbus_call, "corvid": corvid_call}
