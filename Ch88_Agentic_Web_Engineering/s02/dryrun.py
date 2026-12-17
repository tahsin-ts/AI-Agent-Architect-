# One dry run per listing, on the same seeded web the tests use.
import asyncio
import json

from extract import extract
from fetcher import SimWeb
from mcp_client import McpClient
from orchestrate import Watch, open_db
from partner_api import serve, KEY
from prod import ProdWatch, open_prod_db
from rest_client import PartnerClient
from search import Index, canonical
from shipped import shipped_extract, page_text
from web import build, INDEXED

pages, truth, api, cat = build()
arlo = cat[0]

print("Q1 search")
ix = Index(INDEXED)
print(" canonical:", canonical("https://Roomly.example/p/000000/"
                               "?utm_source=feed&color=oak"))
for s, u in ix.search("Larkspur Arlo lounge chair", k=4):
    print(f"  {s:6.2f}  {u}")
print(" blog pages kept out:", all("/blog/" not in u for _, u in
                                   ix.search("Larkspur", k=50)))

print("\nQ2 extraction")
for url in ["https://nordnest.example/p/063352?utm_source=feed",
            "https://casaluxe.example/p/126704?utm_source=feed"]:
    html, t = pages[url], truth[url]
    flags = [k for k in ("coupon", "was", "carousel", "var", "inject")
             if t.get(k)]
    e = extract(html)
    print(f" {url.split('?')[0]}  truth {t['price']}  page has {flags}")
    print(f"   shipped (mock model): {shipped_extract(html)['price']}")
    print(f"   ladder: {e['price']} {e['currency']} via {e['method']}"
          f" conf {e['confidence']}")
txt = page_text(pages["https://casaluxe.example/p/126704?utm_source=feed"])
print("   text the model saw:", txt[:110].replace("\n", " "), "...")

print("\nQ3 MCP over stdio")
c = McpClient()
init = c.start()
print(" initialize ->", init["serverInfo"], init["protocolVersion"])
print(" tools/list ->", [t["name"] for t in
                         c.rpc("tools/list")["result"]["tools"]])
r = c.call("search_products", query="Larkspur Arlo lounge chair", k=2)
print(" search_products ->", json.dumps(r))
print(" extract_price ->", c.call("extract_price",
                                  url=r["results"][0]["url"]))
try:
    c.call("extract_price", url="https://nowhere.example/p/1")
except RuntimeError as e:
    print(" extract_price bad url -> isError:", e)
c.close()

print("\nQ4 REST client, server scripted to answer 429 then 503")
srv, base, f = serve(api, script=[429, 503])
pc = PartnerClient(base, KEY)
o = pc.offers(arlo["gtin"])
print(f" offers {o}\n calls {pc.calls}, retries {pc.retries}")
pc.offers(arlo["gtin"])
print(f" again: calls {pc.calls} (answered 304, body reused)")
srv.shutdown()

print("\nQ5 one product through the loop")
srv, base, f = serve(api)
w = Watch(pages, PartnerClient(base, KEY), open_db())
asyncio.run(w.run([arlo]))
for h, p, t in w.web.log:
    print(f"  t={t:4.1f}s  GET {h}{p}")
for r in w.db.execute("SELECT site, price, currency, method, confidence"
                      " FROM offers ORDER BY price"):
    print("  stored", r)
print("  skipped", w.db.execute("SELECT url, reason FROM skipped"
                                ).fetchall())
print("  second run 1 h later:", asyncio.run(w.run([arlo], now=3600)))

print("\nQ6 nordnest.example (Crawl-delay: 2), three products")
three = [p for p in cat if p["name"] in
         ("Cove floor lamp", "Elm bookcase", "Hale desk lamp")]
for name, W, db in [("Q5", Watch, open_db()),
                    ("prod", ProdWatch, open_prod_db())]:
    w = W(pages, PartnerClient(base, KEY), db)
    asyncio.run(w.run(three))
    times = [t for h, p, t in w.web.log if h == "nordnest.example"
             and p.startswith("/p/")]
    sk = [r for r, n in w.skipped() for _ in range(n)
          if r == "http_429"]
    print(f"  {name:4s} page GETs at {times}  429s {len(sk)}")
srv.shutdown()
