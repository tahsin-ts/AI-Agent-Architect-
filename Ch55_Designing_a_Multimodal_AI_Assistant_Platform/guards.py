# Guards every call to OCR, the vision model and the LLM goes
# through. Time comes from a clock object so tests can fake it.
import random

class Clock:                       # fake clock: sleep() is instant
    def __init__(self): self.t = 0.0
    def now(self): return self.t
    def sleep(self, s): self.t += s

class Retryable(Exception): pass   # 429, 503, timeout
class Fatal(Exception): pass       # 400, bad file: never retry
class Open(Exception): pass        # breaker is open

def retry(call, clock, tries=4, base=0.5, cap=8.0, deadline=20.0,
          rng=random.Random(7)):
    """Full-jitter backoff, stopped by tries or by the deadline."""
    start, log = clock.now(), []
    for n in range(1, tries + 1):
        try:
            return call(), log
        except Retryable as e:
            wait = rng.uniform(0, min(cap, base * 2 ** (n - 1)))
            log.append(f"try {n}: {e}; wait {wait:.2f}s")
            if n == tries or clock.now() + wait - start > deadline:
                raise Retryable(f"gave up after {n} tries: {e}")
            clock.sleep(wait)

class Breaker:
    """Opens after `fails` failures in a row, probes after `cool`."""
    def __init__(self, clock, fails=3, cool=30.0):
        self.clock, self.fails, self.cool = clock, fails, cool
        self.n, self.opened = 0, None
    def call(self, fn):
        if self.opened is not None:
            if self.clock.now() - self.opened < self.cool:
                raise Open("breaker open")
            self.opened = None            # half-open: one probe
        try:
            out = fn()
        except Retryable:
            self.n += 1
            if self.n >= self.fails:
                self.opened = self.clock.now()
            raise
        self.n = 0
        return out

class Bucket:
    """Token bucket: `rate` calls a second, bursts up to `size`."""
    def __init__(self, clock, rate, size):
        self.clock, self.rate, self.size = clock, rate, size
        self.tokens, self.last = size, clock.now()
    def take(self):
        now = self.clock.now()
        self.tokens = min(self.size, self.tokens
                          + (now - self.last) * self.rate)
        self.last = now
        if self.tokens < 1:
            self.clock.sleep((1 - self.tokens) / self.rate)
            self.tokens, self.last = 1, self.clock.now()
        self.tokens -= 1
