# The five first-month incidents through the grounded agent (5.3) and the production agent (5.5).
from minibrowser import Browser, Server
from pages import page
import agent, prod_agent

JOB = {"date": "2026-05-16", "pallets": 6, "ref": "TW-88412"}
CASES = [("I1 confirmation after 9.5 s", "slowconf", False),
         ("I2 date field reformats", "dmy", False),
         ("I3 loading dialog over the form", "spinner", False),
         ("I4 session expired: sign-in page", "login", False),
         ("I5 job delivered twice", "dup", True)]

def run(version, fn, rebook_on_unconfirmed, pre_booked):
    srv = Server()
    if pre_booked:
        srv.bookings.append(("BF-25564", JOB["ref"])); srv.log.append("BOOKED BF-25564 TW-88412 (earlier)")
    b = Browser(page(version, server=srv), srv, render=lambda s: page(version, server=s))
    st, d = fn(b, JOB, [])
    if st == "unconfirmed" and rebook_on_unconfirmed:     # what operations did by hand
        b2 = Browser(page(version, server=srv), srv); st, d = fn(b2, JOB, [])
        d += " (rebooked by hand)"
    n = len([x for x in srv.bookings if x[1] == JOB["ref"]])
    return st, d, n, b.now

if __name__ == "__main__":
    print(f"{'incident':<34}{'agent':<12}{'result':<52}{'bookings':>8}{'time':>8}")
    for name, v, pre in CASES:
        for an, mod, rebook in (("grounded", agent, True), ("production", prod_agent, False)):
            try:
                st, d, n, t = run(v, mod.book_pickup, rebook, pre)
                res = f"{st}: {d}"
            except Exception as e:
                res, n, t = f"crash: {type(e).__name__}", "-", 0
            print(f"{name:<34}{an:<12}{res[:50]:<52}{n:>8}{t / 1000:>7.1f}s")
