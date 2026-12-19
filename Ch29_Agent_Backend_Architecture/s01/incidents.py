# The four pilot incidents, replayed through the Q5 service and the
# production service, one invoice each.
from data import raw
from evaluate import play
from prod import Prod
from service import Service

BASE = dict(tenant="t07", lost=0, crash=None, clicks=1,
            decision="approve", wait_h=2.0, restart=False,
            reser=False, scanner=False, reenter=False, t=0.0)


def case(n, amount, **kw):
    b = dict(invoice=f"T07-INV-9{n:04d}", supplier="Bexley Freight",
             amount=amount, po="PO-41203")
    return dict(BASE, key=b["invoice"].lower(), body=b, raw=raw(b),
                **kw)


def trial(title, make, c):
    print(title)
    for d in (Service(**make), Prod(**make)):
        cc = dict(c)
        play(d, [cc])
        keys = sorted(d.payments.by_key)
        print(f"  {d.name:24} outcome {d.outcome(cc):8} payments "
              f"{len(d.payments.made)} approvals {d.approvals(cc)} "
              f"by-scanner {d.scanned} keys {keys}")


if __name__ == "__main__":
    c1 = case(1, 3400.0)
    trial("I1 payment reply lost, worker retries the step",
          dict(lost={c1["body"]["invoice"]}), c1)
    trial("I2 mail scanner opens the approval link first", {},
          case(2, 8200.0, scanner=True, decision="reject"))
    trial("I3 approver on leave for 12 days", {},
          case(3, 9100.0, wait_h=290.0))
    trial("I4 client re-serialises its retry; clerk re-enters", {},
          case(4, 2600.0, lost=1, reser=True, reenter=True))
