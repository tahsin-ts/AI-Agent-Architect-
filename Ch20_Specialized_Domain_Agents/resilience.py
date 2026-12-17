# Q5a · Retries with full jitter inside a deadline, a breaker, a budget.
import random
import time

class Transient(Exception):
    """Timeout, 429 or 5xx: another try may work."""

class Fatal(Exception):
    """400, 401, 403: the same request fails the same way again."""

class BreakerOpen(Transient):
    """The service failed too often; do not call it for a while."""

class Breaker:
    def __init__(self, limit=5, cooldown=30.0, clock=time.monotonic):
        self.limit, self.cooldown, self.clock = limit, cooldown, clock
        self.fails, self.opened = 0, None

    def allow(self):
        if self.opened is None:
            return True
        return self.clock() - self.opened >= self.cooldown  # half-open

    def record(self, ok):
        if ok:
            self.fails, self.opened = 0, None
            return
        self.fails += 1
        if self.fails >= self.limit:
            self.opened = self.clock()

class RetryBudget:
    """Retries may add at most `ratio` of first tries, plus a floor."""
    def __init__(self, ratio=0.10, floor=20):
        self.ratio, self.floor = ratio, floor
        self.firsts = self.retries = 0

    def take(self):
        if self.retries < self.floor + self.ratio * self.firsts:
            self.retries += 1
            return True
        return False

def call(fn, *, breaker, budget, deadline=20.0, per_try=10.0,
         base=0.5, cap=8.0, tries=4, rng=random,
         clock=time.monotonic, sleep=time.sleep, note=None):
    """Run fn(timeout=...) until it works, or say why not."""
    start = clock()
    budget.firsts += 1
    for attempt in range(tries):
        if not breaker.allow():
            raise BreakerOpen("breaker open")
        left = deadline - (clock() - start)
        try:
            result = fn(timeout=min(per_try, left))
        except Transient as err:          # Fatal is not caught
            breaker.record(False)
            last = err
        else:
            breaker.record(True)
            return result
        wait = rng.uniform(0, min(cap, base * 2 ** attempt))
        if attempt == tries - 1:
            raise last
        if clock() - start + wait > deadline:
            raise Transient(f"deadline: {last}")
        if not budget.take():
            raise Transient(f"retry budget spent: {last}")
        if note:
            note(f"try {attempt + 1}: {last}; wait {wait:.1f} s")
        sleep(wait)
