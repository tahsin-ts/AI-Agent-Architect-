# The research loop: for each of our products, search, then fetch and
# extract competitor pages concurrently (one queue per host), verify the
# match, and keep the offer with the time it was read. Partner sites are
# read through their REST API instead of their pages.
import asyncio
import os
import sqlite3
from urllib.parse import urlsplit

from extract import extract
from fetcher import SimWeb, disallowed, LATENCY
from search import Index
from web import INDEXED

HERE = os.path.dirname(os.path.abspath(__file__))
PARTNERS = {"homeplus.example", "roomly.example"}


def open_db(fx=(("USD", 1.0),)):
    db = sqlite3.connect(":memory:")
    db.executescript(open(os.path.join(HERE, "schema.sql")).read())
    db.executemany("INSERT INTO fx VALUES (?, ?)", fx)
    return db


class Watch:
    def __init__(self, pages, partner, db, ttl=6 * 3600):
        self.index, self.web = Index(INDEXED), SimWeb(pages)
        self.partner, self.db, self.ttl = partner, db, ttl
        self.clock, self.locks, self.robots = {}, {}, {}
        self.now = 0.0                       # wall time of this run
        self.stats = {"fetched": 0, "cached": 0, "stored": 0}

    def fresh(self, gtin, site):
        row = self.db.execute(
            "SELECT fetched_at FROM offers WHERE gtin=? AND site=?",
            (gtin, site)).fetchone()
        return row is not None and self.now - row[0] < self.ttl

    def store(self, p, site, url, e, method):
        self.db.execute(
            "INSERT INTO offers VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT"
            "(gtin, site) DO UPDATE SET price=excluded.price, currency="
            "excluded.currency, fetched_at=excluded.fetched_at",
            (p["gtin"], site, url, e["price"], e["currency"], method,
             e["confidence"], int(e["in_stock"]), self.now))
        self.stats["stored"] += 1

    def skip(self, url, reason):
        self.db.execute("INSERT INTO skipped VALUES (?,?,?)",
                        (url, reason, self.now))

    def get(self, host, url):
        t = max(self.clock.get(host, 0.0), self.now)
        self.clock[host] = t + LATENCY
        self.stats["fetched"] += 1
        return self.web.get(url, t)

    def matches(self, p, html, e):
        if e["gtin"]:
            return e["gtin"] == p["gtin"]
        return f"<h1>{p['brand']} {p['name']}</h1>" in html

    def fetch_page(self, host, url):
        for attempt in range(3):             # retry unclear pages
            status, headers, html = self.get(host, url)
            if status != 200:
                return status, html, None
            e = extract(html)
            if e["method"] != "ambiguous":
                break
        return status, html, e

    def unpriced(self, p, url, e):
        self.skip(url, e["method"])

    async def visit(self, p, url):
        host, path = urlsplit(url).netloc, urlsplit(url).path
        async with self.locks.setdefault(host, asyncio.Lock()):
            if self.fresh(p["gtin"], host):
                self.stats["cached"] += 1; return
            if host not in self.robots:
                robots = f"https://{host}/robots.txt"
                self.robots[host] = self.get(host, robots)[2]
            if disallowed(self.robots[host], path):
                return self.skip(url, "robots")
            status, html, e = self.fetch_page(host, url)
            if status != 200:
                return self.skip(url, f"http_{status}")
            if e["price"] is None:
                return self.unpriced(p, url, e)
            if not self.matches(p, html, e):
                return self.skip(url, "wrong_product")
            if not 0.3 <= e["price"] / p["our_price"] <= 3:
                return self.skip(url, "implausible")
            self.store(p, host, url, e, e["method"])

    async def from_partners(self, p):
        offers = await asyncio.to_thread(self.partner.offers, p["gtin"])
        for o in offers:
            if not self.fresh(p["gtin"], o["seller"]):
                self.store(p, o["seller"], "api", {
                    "price": o["price"], "currency": o["currency"],
                    "confidence": 1.0, "in_stock": True}, "api")

    async def research(self, p):
        hits = self.index.search(f"{p['brand']} {p['name']}", k=12)
        best = {}                            # top hit per host
        for _, u in hits:
            best.setdefault(urlsplit(u).netloc, u)
        urls = [u for h, u in best.items() if h not in PARTNERS]
        await asyncio.gather(self.from_partners(p),
                             *(self.visit(p, u) for u in urls))

    async def run(self, catalogue, now=0.0):
        self.now = now
        self.stats = {"fetched": 0, "cached": 0, "stored": 0}
        for p in catalogue:
            self.db.execute(
                "INSERT OR IGNORE INTO products VALUES (?,?,?,?)",
                (p["gtin"], p["name"], p["brand"], p["our_price"]))
        await asyncio.gather(*(self.research(p) for p in catalogue))
        end = max(self.clock.values(), default=now)
        self.stats["virtual_s"] = round(max(end - now, 0.0), 1)
        return self.stats

    def report(self):
        sql = open(os.path.join(HERE, "report.sql")).read()
        return self.db.execute(sql).fetchall()

    def skipped(self):
        return self.db.execute(
            "SELECT reason, COUNT(*) FROM skipped "
            "GROUP BY reason ORDER BY 2 DESC").fetchall()
