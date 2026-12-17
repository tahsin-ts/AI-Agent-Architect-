# 5.7: recorded flow with healed selectors against the grounded agent, on all four page versions.
from minibrowser import Browser
from pages import page
from heal_bot import healed
import agent
JOB = {"date": "2026-05-16", "pallets": 6, "ref": "TW-88412"}
print(f"{'page':<6}{'design':<10}{'result':<46}portal side effects")
for v in ("v1", "v2", "v3", "v4"):
    for name, fn in (("healing", lambda b: healed(b, JOB)), ("grounded", lambda b: agent.book_pickup(b, JOB, []))):
        b = Browser(page(v)); st, d = fn(b)
        print(f"{v:<6}{name:<10}{(st + ': ' + d)[:44]:<46}{', '.join(b.server.log) or '-'}")
