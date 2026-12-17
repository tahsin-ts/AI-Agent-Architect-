# Values for the Step 5 dry runs: the logs the agents write, printed for one case each.
from minibrowser import Browser, Server
from pages import page
import agent, prod_agent
JOB = {"date": "2026-05-16", "pallets": 6, "ref": "TW-88412"}

print("== Q2 grounded agent on v4 (button renamed 'Confirm pickup')")
log = []; b = Browser(page("v4")); print("  ", agent.book_pickup(b, JOB, log)); print("\n".join("   " + l for l in log))
print("   portal:", b.server.log or "-")
print("== Q4 production agent on I1 (confirmation after 9.5 s)")
srv = Server(); log = []
b = Browser(page("slowconf", server=srv), srv, render=lambda s: page("slowconf", server=s))
print("  ", prod_agent.book_pickup(b, JOB, log)); print("\n".join("   " + l for l in log))
print(f"   t={b.now:>5} reload; bookings for TW-88412: {[r for r, ref in srv.bookings if ref == JOB['ref']]}")
