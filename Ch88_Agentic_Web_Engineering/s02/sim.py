# Step 7: four designs on ten seeded webs (20 products, 6 sites each).
# Counts are totals over the ten webs. Model calls are mocked.
import asyncio
from urllib.parse import urlsplit

from evaluate import score, lowest, true_lowest, lowest_errors
from extract import extract
from orchestrate import Watch, open_db
from partner_api import serve, KEY
from prod import ProdWatch, open_prod_db
from rest_client import PartnerClient
from search import Index, canonical
from shipped import shipped_run
import web


def ladder_only(index, pages, cat):
    served = {canonical(u): h for u, h in pages.items()}
    rows = []
    for p in cat:
        best = {}
        for _, u in index.search(f"{p['brand']} {p['name']}", k=12):
            best.setdefault(urlsplit(u).netloc, u)
        for host, u in best.items():
            e = extract(served[u])
            if e["price"] is not None:
                rows.append((p["gtin"], host, u, e["price"],
                             e["currency"]))
    return rows


def offers(db):
    return db.execute("SELECT gtin, site, url, price, currency "
                      "FROM offers").fetchall()


designs = ["A shipped: page text to model", "B ladder, no checks",
           "C rebuilt loop (Q5)", "D production loop"]
tot = {d: [0, 0, 0, 0, 0] for d in designs}
for seed in range(1, 11):
    pages, truth, api, cat = web.build(seed)
    ix, tl = Index(web.INDEXED), true_lowest(truth)
    srv, base, _ = serve(api)
    runs = {designs[0]: (shipped_run(ix, pages, cat), True),
            designs[1]: (ladder_only(ix, pages, cat), True)}
    for d, W, db in [(designs[2], Watch, open_db()),
                     (designs[3], ProdWatch, open_prod_db())]:
        asyncio.run(W(pages, PartnerClient(base, KEY), db).run(cat))
        runs[d] = (offers(db), False)
    srv.shutdown()
    for d, (rows, robots_blind) in runs.items():
        s = score(rows, truth, cat)
        bad = s["wrong_price"] + s["wrong_product"] + s["wrong_currency"]
        deny = sum(1 for r in rows if r[1] == "deskdepot.example")
        t = tot[d]
        t[0] += s["right"]; t[1] += bad; t[2] += deny
        t[3] += lowest_errors(lowest(rows, d != designs[0]), tl)
        t[4] += len(tl)
print(f"{'design':32s}{'right':>7s}{'wrong':>7s}{'robots':>8s}"
      f"{'lowest wrong':>14s}")
for d, (r, b, deny, lw, n) in tot.items():
    print(f"{d:32s}{r:>7}{b:>7}{deny:>8}{lw:>8} of {n}")
