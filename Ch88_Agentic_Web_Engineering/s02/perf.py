# [M] measured on this machine: median of repeated runs.
import statistics
import time

from extract import extract
from mcp_client import McpClient
from partner_api import serve, KEY
from rest_client import PartnerClient
from search import Index
from web import build, INDEXED

pages, truth, api, cat = build()


def med(fn, n):
    ts = []
    for _ in range(n):
        t = time.perf_counter(); fn(); ts.append(time.perf_counter() - t)
    return statistics.median(ts)


html = pages["https://casaluxe.example/p/126704?utm_source=feed"]
ix = Index(INDEXED)
print(f"extract one page       {med(lambda: extract(html), 2000)*1e6:8.1f} µs")
print(f"build index (96 pages) {med(lambda: Index(INDEXED), 20)*1e3:8.2f} ms")
print(f"BM25 search            "
      f"{med(lambda: ix.search('Larkspur Arlo lounge chair'), 500)*1e3:8.2f}"
      " ms")
c = McpClient(); c.start()
u = "https://casaluxe.example/p/126704"
print(f"MCP tools/call round trip "
      f"{med(lambda: c.call('extract_price', url=u), 300)*1e3:5.2f} ms")
c.close()
srv, base, _ = serve(api)
pc = PartnerClient(base, KEY)
g = cat[0]["gtin"]
print(f"REST call on localhost {med(lambda: pc.offers(g), 200)*1e3:8.2f} ms")
srv.shutdown()
