# Step 8: scaling the gateway. Labels: [A] assumption, [D] provider documentation (here the mock
# providers' published limits), [S] from the Step 7 simulation, [M] measured by Kestrel.
from simulate import run

recs, nim, cor, gw = run("gateway")
ok = [r for r in gw.log if r["outcome"] == "ok"]
avg_lat = sum(r["latency_s"] for r in ok) / len(ok)
normal = [r for r in gw.log if r["t"] < 900 and r["outcome"] == "ok"]
cost_min = sum(r["cost_usd"] for r in normal) / 15
rows_hour = len(gw.log)

def line(label, value, tag):
    print(f"  {label:58} {value:>14} {tag}")

print("Today")
line("calls per minute, average", "500", "[M]")
line("Friday peak multiplier", "1.5x", "[M]")
line("average model latency of a successful call", f"{avg_lat:.2f} s", "[S]")
line("in flight at peak = 750/60 x latency", f"{750 / 60 * avg_lat:.0f}", "[S]")
line("open connections one async pod can hold", "500", "[A]")
line("gateway pods: 1 by load, 3 for two-zone failover", "3", "[A]")
line("gateway work per call (perf.py)", "4.8 us", "[S]")
line("Nimbus limit / Corvid limit, requests per minute", "700 / 600", "[D]")
line("Corvid headroom when it carries the Friday peak alone", f"{600 - 750} rpm", "[S]")
line("model spend per normal minute", f"${cost_min:.3f}", "[S]")
line("model spend per month at 500/min (x 60 x 24 x 30)", f"${cost_min * 43200:,.0f}", "[S]")
line("log rows per hour", f"{rows_hour:,}", "[S]")
line("log storage per day at 220 bytes a row", f"{rows_hour * 24 * 220 / 1e6:,.0f} MB", "[A]")
line("log storage kept for 90 days", f"{rows_hour * 24 * 220 * 90 / 1e9:,.1f} GB", "[A]")

print("Next year: 3x traffic [A]")
for k, mult in (("average", 3.0), ("Friday peak", 4.5)):
    rpm = 500 * mult
    line(f"{k}: calls per minute", f"{rpm:,.0f}", "[A]")
    line(f"{k}: Nimbus contracts needed at 700 rpm, 80% target", f"{rpm / (700 * .8):.1f}", "[A]")
    line(f"{k}: fallback capacity short at Corvid 600 rpm", f"{max(0, rpm - 600):,.0f} rpm", "[A]")
line("in flight at the 3x Friday peak", f"{2250 / 60 * avg_lat:.0f}", "[S]")
line("model spend per month at 3x", f"${cost_min * 43200 * 3:,.0f}", "[S]")

import math
print("Scaling table at the Friday peak: 1x / 3x / 10x [A]")
for mult in (1, 3, 10):
    peak = 750 * mult
    fly = peak / 60 * avg_lat
    pods = max(3, math.ceil(fly / 500) * 2 + 1)
    line(f"{mult}x: peak calls per minute", f"{peak:,.0f}", "[A]")
    line(f"{mult}x: in flight at peak", f"{fly:,.0f}", "[S]")
    line(f"{mult}x: gateway pods (2 zones, 500 open each, +1)", f"{pods}", "[A]")
    line(f"{mult}x: Nimbus contracts at 80% of 700 rpm", f"{math.ceil(peak / 560)}", "[A]")
    line(f"{mult}x: Corvid contracts to carry the peak alone", f"{math.ceil(peak / 600)}", "[A]")
    line(f"{mult}x: model spend per month", f"${cost_min * 43200 * mult:,.0f}", "[S]")
    line(f"{mult}x: log kept 90 days", f"{rows_hour * mult * 24 * 220 * 90 / 1e9:,.1f} GB", "[A]")

all_ok = [r for r in gw.log if r["outcome"] == "ok"]
hour_cost = sum(r["cost_usd"] for r in all_ok)
extra = hour_cost - cost_min * 60
print("Sensitivity, today's traffic [S]")
line("cost of the simulated hour with the outage", f"${hour_cost:.2f}", "[S]")
line("cost of a normal hour (spend per minute x 60)", f"${cost_min * 60:.2f}", "[S]")
line("extra cost of one 15-minute outage on Corvid", f"${extra:.2f}", "[S]")
for lat in (avg_lat, avg_lat * 1.5, avg_lat * 2):
    line(f"in flight at peak if latency is {lat:.1f} s", f"{750 / 60 * lat:.0f}", "[S]")
for pk in (1.5, 2.0, 3.0):
    line(f"Corvid short if Nimbus fails at a {pk}x peak", f"{max(0, 500 * pk - 600):,.0f} rpm", "[A]")
