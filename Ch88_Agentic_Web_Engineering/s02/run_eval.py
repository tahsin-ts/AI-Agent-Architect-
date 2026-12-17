# Shipped price watch vs the rebuilt one, scored against ground truth.
import asyncio
from collections import Counter

from evaluate import (score, cheaper_set, true_cheaper, lowest,
                      true_lowest, lowest_errors, truth_map)
from orchestrate import Watch, open_db
from partner_api import serve, KEY
from rest_client import PartnerClient
from search import Index, canonical
from shipped import shipped_run
from web import build, INDEXED

pages, truth, api, cat = build()
tc, tl = true_cheaper(truth, cat), true_lowest(truth)

print("== shipped: search, page text to the model (mocked), store ==")
off = shipped_run(Index(INDEXED), pages, cat)
print(score(off, truth, cat))
tm, why = truth_map(truth), Counter()
for g, s, u, price, cur in off:
    t = tm.get((g, s))
    if t and canonical(t["url"]) == u and price != t["price"]:
        why[next((k for k in ("inject", "coupon", "was", "carousel",
                              "var") if t.get(k)), "currency")] += 1
print("wrong price, page had:", dict(why))
sc = cheaper_set(off, cat, as_usd=False)
print(f"'competitor is cheaper' alerts {len(sc)}, false {len(sc - tc)},"
      f" missed {len(tc - sc)}")
n = lowest_errors(lowest(off, False), tl)
print(f"lowest competitor price wrong for {n} of {len(tl)} products")
print("robots.txt read: never; deskdepot pages fetched:",
      sum(1 for o in off if o[1] == "deskdepot.example"))

print("\n== rebuilt: API first, ladder extraction, verify, SQL ==")
srv, base, _ = serve(api)
w = Watch(pages, PartnerClient(base, KEY), open_db())
print(asyncio.run(w.run(cat)))
rows = w.db.execute("SELECT gtin, site, url, price, currency "
                    "FROM offers").fetchall()
print(score(rows, truth, cat))
print("skipped:", w.skipped())
sc = cheaper_set(rows, cat)
print(f"'competitor is cheaper' alerts {len(sc)}, false {len(sc - tc)},"
      f" missed {len(tc - sc)}")
reach = {"homeplus.example", "roomly.example", "nordnest.example",
         "casaluxe.example", "brittlehome.co.uk"}
n = lowest_errors(lowest(rows), true_lowest(truth, reach))
print(f"lowest wrong for {n} of {len(tl)} (sites it may read)")
print("report rows:", len(w.report()))
srv.shutdown()
