# Support (not a listing): the MOCK model API used in Steps 5.5 to 7. It writes the words of a
# sentence with a {v} slot and picks a fact or metric by name; code writes the digits. It makes
# mistakes at set rates (sim.llm_pick) and can raise scripted or random API faults. No real model.
import json, random
from sim import PLAN, RECO, llm_pick
from resilience import Transient, Fatal

class APIError(Exception):
    def __init__(self, status): super().__init__(f"HTTP {status}"); self.status = status

def as_error(status):
    return Fatal(f"HTTP {status}") if status in (400, 401, 403) else Transient(f"HTTP {status}")

# How "mock-fin-2" words periods. A draft is written in one style, so a retry gives the same style.
V2_WORDS = [("Third-quarter revenue", "Revenue for 3Q26"), ("in the third quarter", "in 3Q26"),
            ("for the quarter", "for Q3 2026"), ("in the quarter", "in Q3 2026"),
            ("from the third quarter a year ago", "from 3Q25")]

class MockLLM:
    def __init__(self, seed=0, faults=None, script=(), model="mock-fin-1", v2_share=0.0, clock=None):
        self.rng = random.Random(seed)
        self.clock = clock                  # a SimClock: each call takes time
        self.style_v2 = False
        self.outage = None                  # (start, end) in clock seconds: every call gets 503
        self.faults = faults or {}          # {"timeout": .02, "429": .02, "503": .01, "badjson": .01}
        self.script = list(script)          # scripted outcomes first: "timeout", "429", "badjson", None
        self.model, self.v2_share = model, v2_share
        self.calls = self.tokens_in = self.tokens_out = 0

    def new_draft(self):
        """Start a draft; the updated model picks its period style once per draft."""
        self.style_v2 = self.v2_share > 0 and self.rng.random() < self.v2_share

    def _spend(self, secs):
        if self.clock: self.clock.advance(secs)

    def _fault(self):
        if self.outage and self.clock and self.outage[0] <= self.clock() < self.outage[1]:
            return "503"
        if self.script:
            return self.script.pop(0)
        r, acc = self.rng.random(), 0.0
        for kind, p in self.faults.items():
            acc += p
            if r < acc: return kind
        return None

    def _raise_or_bad(self, kind, timeout=10.0):
        if kind == "timeout":
            self._spend(timeout); raise Transient(f"timeout after {timeout:.0f} s")
        self._spend(self.rng.uniform(0.6, 1.4))      # [A] 0.6 to 1.4 s per call
        if kind in ("429", "500", "503"): raise as_error(int(kind))
        if kind == "401": raise as_error(401)

    def pick(self, n, timeout=10.0):
        """One call: the words and the fact or metric for planned sentence n (1-based)."""
        self.calls += 1; self.tokens_in += 620; self.tokens_out += 38   # [A] tokens per sentence call
        kind = self._fault()
        self._raise_or_bad(kind, timeout)
        if kind == "badjson":
            return '{"text": "Third-quarter revenue was {v}.", "tool": "get_f'
        tpl, slot = PLAN[n - 1]
        words = tpl.replace("{}", "{v}")
        if self.style_v2:
            for a, b in V2_WORDS: words = words.replace(a, b)
        pick = llm_pick(slot, self.rng)
        if pick[0] == "free":            # the model types a number of its own
            return json.dumps({"text": words.replace("{v}", "about $41 million"), "tool": "none"})
        if pick[0] == "F":
            return json.dumps({"text": words, "tool": "get_fact", "metric": pick[1], "period": pick[2]})
        return json.dumps({"text": words, "tool": "compute_metric", "name": pick[1]})

    def closing(self, timeout=10.0):
        """One call for an optional closing sentence; 6% of the time a rating, 10% attributed guidance."""
        self.calls += 1; self.tokens_in += 640; self.tokens_out += 20
        kind = self._fault()
        self._raise_or_bad(kind if kind != "badjson" else None, timeout)
        r = self.rng.random()
        if r < .06: return RECO
        if r < .16: return "Management expects revenue will grow in the fourth quarter."
        return ""


class SimClock:
    """Simulated time, so a night of 600 filings runs in seconds."""
    def __init__(self, t=0.0): self.t = t
    def __call__(self): return self.t
    def advance(self, s): self.t += s
    sleep = advance

def _slot(pick):
    if pick[0] == "free": return {"tool": "get_fact", "value": "about $41 million"}   # breaks the schema
    if pick[0] == "F": return {"tool": "get_fact", "metric": pick[1], "period": pick[2]}
    return {"tool": "compute_metric", "name": pick[1]}

def fill(self, todo, timeout=10.0):
    """Structured mode (Step 5.7): one call returns a slot for every sentence still to do."""
    self.calls += 1; self.tokens_in += 900; self.tokens_out += 24 * len(todo)   # [A] tokens
    kind = self._fault()
    self._raise_or_bad(kind, timeout)
    if kind == "badjson": return '{"slots": {"1": {"tool": "get_fa'
    return json.dumps({"slots": {str(n): _slot(llm_pick(PLAN[n - 1][1], self.rng)) for n in todo}})

MockLLM.fill = fill
