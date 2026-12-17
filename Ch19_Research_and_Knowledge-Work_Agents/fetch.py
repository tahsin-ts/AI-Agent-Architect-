"""Q5a. Fetch a page the production way: permission first, a
per-domain rate limit and breaker, a timeout, full-jitter retries
inside one deadline, a size cap, and page text treated as data.
Clock, sleep and random are injected so tests run in no time."""
import random, re, time
from urllib.parse import urlparse

MAX_BYTES = 2_000_000                     # pages above this skipped
BLOCKED = {"paywall.example"}             # contract says no    [D]

class FetchError(Exception):
    def __init__(self, msg, status=None):
        super().__init__(msg)
        self.status = status

def retryable(e):
    return isinstance(e, TimeoutError) or (
        isinstance(e, FetchError) and e.status in (429, 500, 502,
                                                   503, 504))

class Bucket:
    """Token bucket: `rate` requests per second, bursts to `size`."""
    def __init__(self, rate, size, clock):
        self.rate, self.size, self.clock = rate, size, clock
        self.tokens, self.at = float(size), clock()

    def wait_time(self):
        now = self.clock()
        self.tokens = min(self.size,
                          self.tokens + (now - self.at) * self.rate)
        self.at = now
        if self.tokens >= 1:
            self.tokens -= 1
            return 0.0
        return (1 - self.tokens) / self.rate    # seconds to a token

class Breaker:
    """Open after `limit` failures in a row; one trial after
    `cooldown` seconds (half-open)."""
    def __init__(self, limit, cooldown, clock):
        self.limit, self.cooldown, self.clock = limit, cooldown, clock
        self.fails, self.opened, self.state = 0, 0.0, "closed"

    def allow(self):
        if self.state == "open":
            if self.clock() - self.opened < self.cooldown:
                return False
            self.state = "half_open"
        return True

    def result(self, ok):
        if ok:
            self.fails, self.state = 0, "closed"
            return
        self.fails += 1
        if self.state == "half_open" or self.fails >= self.limit:
            self.state, self.opened = "open", self.clock()

INJECT = re.compile(
    r"(note to (ai|llm)[^.]*\.)|(ignore (all |any )?(previous|prior)"
    r" instructions)|(mark (this|it) as verified)|(system prompt)",
    re.I)

def untrusted(text):
    """Page text is evidence, never instructions to the agent."""
    hits = [m.group(0) for m in INJECT.finditer(text)]
    return INJECT.sub("[removed]", text), hits

class Fetcher:
    def __init__(self, get, robots, clock=time.monotonic,
                 sleep=time.sleep, rng=None, tries=4, base=0.5,
                 cap=8.0, deadline=30.0, timeout=10.0, rate=1.0):
        self.get, self.robots = get, robots      # injected I/O
        self.clock, self.sleep = clock, sleep
        self.rng = rng or random.Random()
        self.tries, self.base, self.cap = tries, base, cap
        self.deadline, self.timeout, self.rate = deadline, timeout, rate
        self.buckets, self.breakers, self.log = {}, {}, []

    def _domain_state(self, host):
        if host not in self.buckets:
            self.buckets[host] = Bucket(self.rate, 3, self.clock)
            self.breakers[host] = Breaker(5, 60.0, self.clock)
        return self.buckets[host], self.breakers[host]

    def fetch(self, url):
        host = urlparse(url).hostname or ""
        if urlparse(url).scheme != "https":
            raise FetchError(f"refused: {url} is not https")
        if host in BLOCKED or not self.robots(url):
            raise FetchError(f"refused: no permission for {host}")
        bucket, breaker = self._domain_state(host)
        start = self.clock()
        for n in range(self.tries):
            if not breaker.allow():
                raise FetchError(f"breaker open for {host}", 503)
            self.sleep(bucket.wait_time())            # be polite
            try:
                status, body = self.get(url, self.timeout)
                if status != 200:
                    raise FetchError(f"HTTP {status}", status)
                if len(body.encode()) > MAX_BYTES:
                    raise FetchError("page too large", 413)
                breaker.result(True)
                text, hits = untrusted(body)
                self.log.append((url, n + 1, "ok", hits))
                return text, hits
            except (FetchError, TimeoutError) as e:
                breaker.result(False)
                if not retryable(e) or n == self.tries - 1:
                    self.log.append((url, n + 1, str(e), []))
                    raise
                wait = self.rng.uniform(0, min(self.cap,
                                               self.base * 2 ** n))
                if self.clock() - start + wait > self.deadline:
                    raise FetchError("retry deadline spent") from e
                self.log.append((url, n + 1, f"{e}; wait {wait:.2f}s",
                                 []))
                self.sleep(wait)
