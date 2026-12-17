# The production loop against the feeds-only alternative, same web.
import asyncio

from alt_feeds import FeedsOnly
from evaluate import lowest, true_lowest, lowest_errors
from partner_api import serve, KEY
from prod import ProdWatch, open_prod_db
from rest_client import PartnerClient
from web import build

pages, truth, api, cat = build()
srv, base, _ = serve(api)
tl = true_lowest(truth)
print(f"{'':30s}{'feeds only':>11s}{'prod loop':>11s}")
out = {}
for name, W in [("feeds", FeedsOnly), ("prod", ProdWatch)]:
    w = W(pages, PartnerClient(base, KEY), open_prod_db())
    st = asyncio.run(w.run(cat))
    rows = w.db.execute("SELECT gtin, site, url, price, currency "
                        "FROM offers").fetchall()
    two = w.db.execute("SELECT COUNT(*) FROM (SELECT gtin FROM offers "
                       "GROUP BY gtin HAVING COUNT(*) >= 3)").fetchone()[0]
    out[name] = [len(rows), len({r[1] for r in rows}), two,
                 lowest_errors(lowest(rows), tl), st["fetched"],
                 len(w.report())]
labels = ["offers", "sellers seen", "products with 3+ sellers",
          "lowest price wrong (/20)", "page fetches", "report rows"]
for i, label in enumerate(labels):
    print(f"{label:30s}{out['feeds'][i]:>11}{out['prod'][i]:>11}")
srv.shutdown()
