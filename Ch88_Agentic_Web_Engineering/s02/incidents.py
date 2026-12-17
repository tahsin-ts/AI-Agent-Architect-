# The four production incidents, replayed on the rebuilt loop (Q5) and
# on the production loop (Q6), with the same web and the same API.
import asyncio

from evaluate import score, lowest, true_lowest, lowest_errors
from orchestrate import Watch, open_db
from partner_api import serve, KEY
from prod import ProdWatch, open_prod_db
from rest_client import PartnerClient
from web import build

pages, truth, api, cat = build()
srv, base, _ = serve(api)
REACH = {"homeplus.example", "roomly.example", "nordnest.example",
         "casaluxe.example", "brittlehome.co.uk"}
res = {}
for name, W, db in [("Q5", Watch, open_db()),
                    ("prod", ProdWatch, open_prod_db())]:
    w = W(pages, PartnerClient(base, KEY), db)
    st = asyncio.run(w.run(cat))
    sk = dict(w.skipped())
    rows = db.execute("SELECT gtin, site, url, price, currency "
                      "FROM offers").fetchall()
    gbp = db.execute("SELECT COUNT(*) FROM offers WHERE currency='GBP'"
                     ).fetchone()[0]
    log = w.web.log
    res[name] = dict(
        gbp_offers=gbp, report_rows=len(w.report()),
        js_skipped=sk.get("needs_js", 0),
        browser_queue=(db.execute("SELECT COUNT(*) FROM browser_queue")
                       .fetchone()[0] if name == "prod" else 0),
        wall_fetches=sum(1 for h, p, t in log if h == "casaluxe.example"
                         and pages.get(f"https://{h}{p}?utm_source=feed",
                                       "").startswith("<html><head>"
                                                      "<title>Your")),
        consent_skips=sk.get("ambiguous", 0) + sk.get("consent_wall", 0),
        http_429=sk.get("http_429", 0), virtual_s=st["virtual_s"],
        right=score(rows, truth, cat)["right"], stored=len(rows),
        lowest_wrong=lowest_errors(lowest(rows),
                                   true_lowest(truth, REACH)))
srv.shutdown()
print(f"{'':26s}{'Q5':>8s}{'prod':>8s}")
labels = [("I1 GBP offers stored", "gbp_offers"),
          ("I1 report rows", "report_rows"),
          ("I2 JS pages dropped", "js_skipped"),
          ("I2 sent to browser queue", "browser_queue"),
          ("I3 fetches of wall pages", "wall_fetches"),
          ("I3 wall pages skipped", "consent_skips"),
          ("I4 429 answers", "http_429"),
          ("I4 slowest host, s", "virtual_s"),
          ("offers stored", "stored"), ("offers right", "right"),
          ("lowest price wrong (/20)", "lowest_wrong")]
for label, k in labels:
    print(f"{label:26s}{res['Q5'][k]:>8}{res['prod'][k]:>8}")
