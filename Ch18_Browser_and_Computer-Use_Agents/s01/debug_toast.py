# 5.6 debugging exercise: release 1.4 reuses one tab for a portal's jobs to save page loads.
# Job B is checked against job A's confirmation, which is still on the page.
from minibrowser import Browser, Server
from pages import page
import agent, prod_agent

A = {"date": "2026-05-16", "pallets": 6, "ref": "TW-88412"}
B = {"date": "2026-05-16", "pallets": 4, "ref": "TW-88413"}

def two_jobs(mod, label):
    srv = Server()
    b = Browser(page("v2", delay=1200), srv, render=lambda s: page("v2", server=s))
    print(f"== {label}")
    for job in (A, B):
        log = []
        st, d = mod.book_pickup(b, job, log)
        portal = [r for r, ref in srv.bookings if ref == job["ref"]]
        print(f"  job {job['ref']}: agent says {st} {d:<10} portal has {portal}")
        for l in log[-2:]:
            print("     " + l)

if __name__ == "__main__":
    two_jobs(agent, "release 1.4: one tab, verify = any 'booked' status")
    two_jobs(prod_agent, "release 1.4.1: verify = a status that changed after the click")
