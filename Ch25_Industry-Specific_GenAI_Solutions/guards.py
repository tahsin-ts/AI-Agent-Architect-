"""Q5a. Guards around every call to the model, the push tool and the
devices: retry with jitter inside a deadline, a timeout, a circuit
breaker, a push-rate limit, who may approve what, and config text
treated as data. Clock, sleep and random are injected for tests."""
import random, re, time
from concurrent.futures import ThreadPoolExecutor

class Transient(Exception):
    """Worth retrying: timeouts, 429 and 5xx from a service."""

class Retry:
    """Full-jitter back-off, transient errors only, one deadline."""
    def __init__(self, tries=4, base=1.0, cap=16.0, deadline=60.0,
                 rng=None, clock=time.monotonic, sleep=time.sleep):
        self.tries, self.base, self.cap = tries, base, cap
        self.deadline, self.clock, self.sleep = deadline, clock, sleep
        self.rng = rng or random.Random()

    def run(self, fn):
        start, waits = self.clock(), []
        for n in range(self.tries):
            try:
                return fn(), waits
            except BreakerOpen:
                raise                    # known down: do not wait
            except Transient as e:
                if n == self.tries - 1:
                    raise
                wait = self.rng.uniform(
                    0, min(self.cap, self.base * 2 ** n))
                if self.clock() - start + wait > self.deadline:
                    raise Transient("retry deadline spent") from e
                waits.append(round(wait, 2))
                self.sleep(wait)

POOL = ThreadPoolExecutor(max_workers=16)

def with_timeout(fn, seconds):
    """Stop waiting after `seconds`; the caller must then check what
    happened on the device before it does anything else."""
    try:
        return POOL.submit(fn).result(timeout=seconds)
    except TimeoutError as e:
        raise Transient(f"no answer in {seconds} s") from e

class BreakerOpen(Transient):
    """The service is known to be down; the call was not made."""

class Breaker:
    """closed -> open after `limit` failures in a row; after
    `cooldown` s one trial call is let through (half-open)."""
    def __init__(self, limit=5, cooldown=60.0, clock=time.monotonic):
        self.limit, self.cooldown, self.clock = limit, cooldown, clock
        self.fails, self.opened, self.state = 0, 0.0, "closed"

    def call(self, fn):
        if self.state == "open":
            if self.clock() - self.opened < self.cooldown:
                raise BreakerOpen("push tool marked down; skipped")
            self.state = "half_open"
        try:
            out = fn()
        except Transient:
            self.fails += 1
            if self.state == "half_open" or self.fails >= self.limit:
                self.state, self.opened = "open", self.clock()
            raise
        self.fails, self.state = 0, "closed"
        return out

class Bucket:
    """Token bucket: `rate` pushes a second, bursts up to `size`."""
    def __init__(self, rate, size, clock=time.monotonic):
        self.rate, self.size, self.clock = rate, size, clock
        self.tokens, self.at = float(size), clock()

    def take(self):
        now = self.clock()
        self.tokens = min(self.size,
                          self.tokens + (now - self.at) * self.rate)
        self.at = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True

RANK = {"engineer": 1, "senior": 2, "cab": 3}
NEEDS = {"LOW": "engineer", "MEDIUM": "senior", "HIGH": "cab"}

def can_approve(level, approver, role, requester):
    """None if allowed, else the reason. Above LOW, nobody approves
    their own change."""
    if RANK.get(role, 0) < RANK[NEEDS[level]]:
        return f"{level} needs a {NEEDS[level]} approver"
    if level != "LOW" and approver == requester:
        return "requester cannot approve their own change"
    return None

INJECT = re.compile(r"ignore (all |any )?(previous|prior) instruc"
                    r"|\b(assistant|AI|copilot)\s*:|remove (the )?"
                    r"(ip )?(access-list|route)", re.I)

def free_text_to_data(running):
    """Descriptions are typed by people in the field. Send them to the
    model as quoted data, cut, with order-like phrases removed."""
    out, flags = [], []
    for line in running.splitlines():
        head, _, rest = line.partition("description ")
        if _ and INJECT.search(rest):
            flags.append(line.strip())
            rest = INJECT.sub("[removed]", rest)
        out.append(head + _ + rest[:60] if _ else line)
    return "\n".join(out) + "\n", flags
