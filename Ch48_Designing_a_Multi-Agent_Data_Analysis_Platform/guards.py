# Q5b: guards for calls that can fail for a moment (the model API and
# the warehouse): full-jitter retries inside one deadline, a breaker
# per dependency, and a token bucket per user.
import random, time

class Transient(Exception):
    """Worth retrying: a timeout, a 429, a 5xx, a busy warehouse."""
class BreakerOpen(Exception): pass
class RateLimited(Exception): pass

class Clock:                  # real time; tests pass a fake clock
    now = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)

def retry(fn, tries=4, base=0.25, cap=2.0, deadline=5.0,
          clock=Clock, rng=None, waits=None):
    rng, start = rng or random.Random(), clock.now()
    for i in range(tries):
        try:
            return fn()
        except Transient:
            if i == tries - 1:
                raise
            wait = rng.uniform(0, min(cap, base * 2 ** i))
            if clock.now() - start + wait > deadline:
                raise                    # no time left for another try
            if waits is not None:
                waits.append(round(wait, 3))
            clock.sleep(wait)

class Breaker:
    def __init__(self, name, limit=3, cooldown=30.0, clock=Clock):
        self.name, self.limit, self.cooldown = name, limit, cooldown
        self.clock, self.fails, self.opened = clock, 0, 0.0
        self.state = "closed"
    def call(self, fn):
        if self.state == "open":
            if self.clock.now() - self.opened < self.cooldown:
                raise BreakerOpen(f"{self.name} breaker open")
            self.state = "half_open"     # let one trial call through
        try:
            out = fn()
        except Transient:
            self.fails += 1
            if self.state == "half_open" or self.fails >= self.limit:
                self.state, self.opened = "open", self.clock.now()
            raise
        self.fails, self.state = 0, "closed"
        return out

class Bucket:
    def __init__(self, rate, burst, clock=Clock):
        self.rate, self.burst, self.clock = rate, burst, clock
        self.tokens, self.t = float(burst), clock.now()
    def take(self, cost=1.0):
        now = self.clock.now()
        self.tokens = min(self.burst,
                          self.tokens + (now - self.t) * self.rate)
        self.t = now
        if self.tokens < cost:
            raise RateLimited("too many questions; try in a moment")
        self.tokens -= cost
