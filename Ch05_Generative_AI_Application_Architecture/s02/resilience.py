# Q2: retries that respect a deadline, and a breaker per provider.
import random
from adapters import Retryable

def backoff(attempt, rng, base=0.2, cap=2.0):
    """Exponential backoff with jitter: 0.1-0.2 s, 0.2-0.4 s, ..."""
    d = min(cap, base * 2 ** attempt)
    return d / 2 + rng.random() * d / 2

class Breaker:
    """closed: calls pass; n failures inside `window` s opens it.
    open: calls are skipped for `cool` s, then one probe is allowed.
    half_open: the probe's result closes or re-opens it."""
    def __init__(self, n=5, window=30.0, cool=20.0):
        self.n, self.window, self.cool = n, window, cool
        self.state, self.fails, self.opened = "closed", [], 0.0
        self.events = []                      # (time, new state)

    def allow(self, now):
        if self.state == "open" and now - self.opened >= self.cool:
            self._to("half_open", now)
            return True                       # this caller is the probe
        return self.state == "closed"

    def failure(self, now):
        if self.state == "half_open":
            self._open(now)
            return
        self.fails = [t for t in self.fails if now - t < self.window]
        self.fails.append(now)
        if len(self.fails) >= self.n:
            self._open(now)

    def success(self, now):
        if self.state != "closed":
            self._to("closed", now)
        self.fails = []

    def _open(self, now):
        self.opened, self.fails = now, []
        self._to("open", now)

    def _to(self, state, now):
        self.state = state
        self.events.append((round(now, 2), state))

def call_with_retry(fn, breaker, start, deadline, rng, tries=2):
    """Calls fn(t) up to `tries` times while the breaker allows it
    and the deadline has not passed.
    Returns (reply or None, time now, attempts)."""
    t, attempts = start, 0
    for attempt in range(tries):
        if not breaker.allow(t) or t - start >= deadline:
            break
        attempts += 1
        try:
            reply = fn(t)
        except Retryable as e:
            breaker.failure(t + e.elapsed)
            t += e.elapsed + backoff(attempt, rng)
            continue
        breaker.success(t)
        return reply, t, attempts
    return None, t, attempts
