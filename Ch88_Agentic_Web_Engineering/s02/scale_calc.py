# Scaling numbers for the price watch. [A] assumed, [D] derived,
# [S] from sim.py / the seeded web, [M] measured in perf.py.
SKUS = {"1x": 2_000, "3x": 6_000, "10x": 20_000}
SITES = {"1x": 6, "3x": 12, "10x": 20}        # [A] competitor sites
PARTNER_SHARE = 1 / 3                         # [A] sites with a feed
LISTED = 0.8                                  # [S] share of SKUs a site lists
DELAY_S = 1.0                                 # [A] mean crawl gap per host
REFRESH = 4                                   # [A] refreshes per day
JS_SHARE = 0.067                              # [S] 6 of 90 pages need JS
BROWSER_S = 4.0                               # [A] seconds per browser page
EXTRACT_US = 72                               # [M] extract one page
TOKENS, USD_PER_M = 6_000, 3.0                # [A] shipped design only

print(f"{'':28s}" + "".join(f"{k:>12s}" for k in SKUS))
rows = {}
for k in SKUS:
    sites = SITES[k]
    scraped = sites * (1 - PARTNER_SHARE)
    pages = SKUS[k] * scraped * LISTED                      # [D]
    per_host_h = SKUS[k] * LISTED * DELAY_S / 3600          # [D]
    api_calls = SKUS[k] * sites * PARTNER_SHARE             # [D]
    browser_h = pages * JS_SHARE * BROWSER_S / 3600         # [D]
    cpu_s = pages * EXTRACT_US / 1e6                        # [D]
    llm = pages * REFRESH * 30 * TOKENS * USD_PER_M / 1e6   # [D]
    offers = SKUS[k] * sites * LISTED                       # [D]
    rows[k] = [f"{pages:,.0f}", f"{per_host_h:.1f} h",
               f"{api_calls:,.0f}", f"{browser_h:.1f} h",
               f"{cpu_s:.1f} s", f"{offers:,.0f}",
               f"{offers * REFRESH * 365 / 1e6:.1f} M",
               f"${llm:,.0f}"]
labels = ["pages per refresh [D]", "slowest host per pass [D]",
          "partner API calls [D]", "browser time per pass [D]",
          "extraction CPU per pass [D]", "live offer rows [D]",
          "history rows per year [D]", "model cost/month, shipped [D]"]
for i, label in enumerate(labels):
    print(f"{label:28s}" + "".join(f"{rows[k][i]:>12s}" for k in SKUS))
print("rebuilt design: no model call per page, so model cost is $0;")
print(f"a {24 / REFRESH:.0f} h refresh window fits while the slowest host "
      "pass stays under it")
