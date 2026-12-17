# The simulated web server side. Time is virtual (seconds), kept per
# host, so runs are repeatable. A page costs 0.3 s; nordnest answers 429
# when asked again within its Crawl-delay of 2 s. No real network.
from urllib.parse import urlsplit

from search import canonical
from web import ROBOTS

LATENCY = 0.3


class SimWeb:
    def __init__(self, pages):
        self.pages = {canonical(u): h for u, h in pages.items()}
        self.last, self.log = {}, []

    def get(self, url, t):
        """-> (status, headers, body). t is the caller's clock."""
        host, path = urlsplit(url).netloc, urlsplit(url).path
        self.log.append((host, path, round(t, 2)))
        if path == "/robots.txt":
            return 200, {}, ROBOTS.get(host, "User-agent: *\n")
        gap = crawl_delay(ROBOTS.get(host, ""))
        since = t - self.last.get(host, -1e9)
        if gap and round(since, 6) < gap:
            return 429, {"Retry-After": str(gap)}, ""
        self.last[host] = t
        body = self.pages.get(canonical(url))
        return (200, {}, body) if body else (404, {}, "")


def crawl_delay(robots):
    for line in robots.splitlines():
        k, _, v = line.partition(":")
        if k.strip().lower() == "crawl-delay":
            return float(v)
    return 0.0


def disallowed(robots, path):
    rules = [line.split(":", 1)[1].strip()
             for line in robots.splitlines()
             if line.lower().startswith("disallow:")]
    return any(r and path.startswith(r) for r in rules)
