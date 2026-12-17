# Guards for every model call, the same module as Scenario 02:
# retries with full jitter in a deadline, a circuit breaker, a budget.
# lets the tests run a 30-second cooldown in no time.

class Clock:
    """Fake time: sleep() moves it on; nothing really waits."""
    def __init__(self, t=0.0):
        self.t = t
    def now(self):
        return self.t
    def sleep(self, s):
        self.t += s

class Transient(Exception):
    """429, 503 or a timeout: another try may work."""

class Fatal(Exception):
    """400 and the like: the same call will fail again."""

class BreakerOpen(Exception):
    """The provider is failing; do not call it now."""

def retry(fn, clock, rng, tries=4, base=0.5, cap=8.0,
          deadline=20.0, log=None):
    """Call fn; on Transient wait uniform(0, base * 2^i),
    capped, and give up after `tries` or past the deadline."""
    start = clock.now()
    for i in range(1, tries + 1):
        try:
            return fn()
        except Transient as e:
            if log is not None:
                log.append(f"t={clock.now():5.2f}s try {i}: {e}")
            if i == tries:
                raise
            wait = rng.uniform(0, min(cap, base * 2 ** (i - 1)))
            if clock.now() + wait - start > deadline:
                raise
            clock.sleep(wait)

class Breaker:
    """Open after `fails` failures in a row. After `cool`
    seconds one probe goes through; success closes it."""
    def __init__(self, clock, fails=3, cool=30.0):
        self.clock, self.fails, self.cool = clock, fails, cool
        self.bad, self.opened = 0, None

    def call(self, fn):
        if self.opened is not None:
            if self.clock.now() - self.opened < self.cool:
                raise BreakerOpen("breaker open")
        try:
            result = fn()
        except Fatal:
            raise                       # a bad request is ours
        except Exception:
            self.bad += 1
            if self.bad >= self.fails or self.opened is not None:
                self.opened = self.clock.now()
            raise
        self.bad, self.opened = 0, None
        return result

class Bucket:
    """At most `rate` calls a second on average, `size` at
    once. take() never waits: the caller defers the note."""
    def __init__(self, clock, rate, size):
        self.clock, self.rate, self.size = clock, rate, size
        self.tokens, self.last = float(size), clock.now()

    def take(self):
        now = self.clock.now()
        self.tokens = min(self.size,
                          self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False
