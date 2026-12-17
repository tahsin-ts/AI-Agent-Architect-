# Production changes to the research loop, one per incident:
# I1 money in other currencies, I2 prices drawn by JavaScript,
# I3 consent walls, I4 Crawl-delay and 429 Retry-After.
from extract import extract
from fetcher import crawl_delay, LATENCY
from orchestrate import Watch, open_db, PARTNERS

FX = (("USD", 1.0), ("GBP", 1.2658))            # I1: daily rate table
CONSENT_WORDS = ("accept all", "we use cookies", "partners use cookies")


def open_prod_db():
    db = open_db(FX)
    db.execute("CREATE TABLE browser_queue (gtin TEXT, url TEXT, "
               "reason TEXT)")
    return db


class ProdWatch(Watch):
    def get(self, host, url):                   # I4: be polite
        gap = crawl_delay(self.robots.get(host, ""))
        t = max(self.clock.get(host, 0.0), self.now)
        last = self.web.last.get(host)
        if gap and last is not None and t - last < gap:
            t = last + gap
        self.clock[host] = t
        status, headers, body = super().get(host, url)
        if status == 429:                        # wait, then once more
            self.clock[host] += float(headers.get("Retry-After", gap))
            status, headers, body = super().get(host, url)
        return status, headers, body

    def fetch_page(self, host, url):             # I3: walls: no retry
        status, headers, html = self.get(host, url)
        if status != 200:
            return status, html, None
        text = html.lower()
        if any(w in text for w in CONSENT_WORDS) and "<h1>" not in text:
            return 200, html, {"price": None, "method": "consent_wall"}
        return 200, html, extract(html)

    def unpriced(self, p, url, e):               # I2: hand to a browser
        if e["method"] == "needs_js":
            self.db.execute("INSERT INTO browser_queue VALUES (?,?,?)",
                            (p["gtin"], url, "needs_js"))
        self.skip(url, e["method"])

    def unpriceable(self):                       # I1: alarm, not hide
        return self.db.execute(
            "SELECT currency, COUNT(*) FROM offers WHERE currency "
            "NOT IN (SELECT currency FROM fx) GROUP BY currency"
        ).fetchall()
