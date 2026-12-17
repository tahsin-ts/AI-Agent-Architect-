# Timings on the build machine (no browser: the mini browser's work only).
import timeit, statistics
from minibrowser import Browser
from pages import page
from snapshot import snapshot, as_text
import agent, prod_agent

JOB = {"date": "2026-05-16", "pallets": 6, "ref": "TW-88412"}
def t(fn, n=2000):
    return statistics.median(timeit.repeat(fn, number=n, repeat=5)) / n * 1e6
b = Browser(page("v2"))
print(f"snapshot() on v2 page        {t(lambda: snapshot(b)):8.1f} us")
print(f"as_text(snapshot())          {t(lambda: as_text(snapshot(b))):8.1f} us")
s = snapshot(b)
print(f"ground() one intent          {t(lambda: agent.ground(s, 'button', 'book pickup')):8.1f} us")
print(f"grounded job, v2             {t(lambda: agent.book_pickup(Browser(page('v2')), JOB, []), 200):8.1f} us")
print(f"production job, v2           {t(lambda: prod_agent.book_pickup(Browser(page('v2')), JOB, []), 200):8.1f} us")
