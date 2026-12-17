# Chapter 88 · Scenario 02 · The Price Report That Quoted a Coupon Banner

A price watch for Larkspur Commerce: for each of our products, search
competitor sites, read the price, store it with the time it was read, and
report where a competitor is cheaper. The web, the partner API and the
model are all simulated on this machine; no real network or model call is
made.

| File | What it is |
|---|---|
| web.py | Seeded web: 6 sites, 90 product pages, blog pages, robots.txt, ground truth |
| shipped.py | What shipped: page text to a model (mocked) |
| search.py | BM25 search, canonical URLs, product pages only (Q1) |
| extract.py | JSON-LD, microdata, visible block; structured data validated, hidden text never read (Q2) |
| mcp_server.py, mcp_client.py | MCP server and client over stdio, JSON-RPC 2.0 (Q3) |
| partner_api.py, rest_client.py | Local partner REST API and its client (Q4) |
| fetcher.py, orchestrate.py | Simulated server side and the async research loop (Q5) |
| schema.sql, report.sql | Store and the "cheaper than us" report with a median |
| prod.py | Production changes for incidents I1 to I4 (Q6) |
| debug_cache.py | 5.6 debugging exercise: cache key without the query |
| alt_feeds.py, compare_alt.py | 5.7 alternative: partner feeds only |
| sim.py | Step 7: four designs on ten seeded webs |
| perf.py, scale_calc.py | Measured timings and scaling numbers |
| test_s02.py | 19 tests |

Run everything: `./run_all.sh` (Python 3.10+, pytest). Outputs land in out/.
