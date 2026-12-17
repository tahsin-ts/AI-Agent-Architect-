"""Scenario 01 scaling [D]: the planned design's per-job figures from
calc_planning.py [S], multiplied out to 1x, 10x and 100x the job volume.
Volumes, peak factor and the search API limit are assumptions [A]."""
JOBS = 900            # [A] jobs a day today
PEAK = 3              # [A] busiest hour is 3x the average hour
SEARCHES = 30.3       # [S] searches per job, planned design
USD = 0.69            # [S] $ per job, planned design
P95_MIN = 6.0         # [S] p95 minutes per job (used as a safe upper time)
API_LIMIT = 50        # [A] search API limit, requests a second
LOOP_USD, LOOP_SEARCH = 12.51, 61.0   # [S] today's loop, cap 200

print(f"{'':34}{'1x':>10}{'10x':>10}{'100x':>10}")
rows = []
for name, f in [
    ("jobs a day", lambda j: j),
    ("searches a day", lambda j: j * SEARCHES),
    ("search req/s at peak", lambda j: j * SEARCHES / 86400 * PEAK),
    ("jobs running at peak", lambda j: j / 86400 * PEAK * P95_MIN * 60),
    ("$ a day, planned", lambda j: j * USD),
    ("$ a day, loop cap 200", lambda j: j * LOOP_USD),
]:
    vals = [f(JOBS * k) for k in (1, 10, 100)]
    print(f"{name:34}" + "".join(f"{v:>10,.1f}" if v < 100 else f"{v:>10,.0f}"
                                 for v in vals))
print(f"search API limit {API_LIMIT} req/s is reached at "
      f"{API_LIMIT / (JOBS * SEARCHES / 86400 * PEAK):.0f}x")
