# Values for the dry-run tables in the book (Steps 5.2, 5.5 and 5.7). Prints what each step computes.
import hashlib, math, random
from invoices import EVAL
from models import extract
from score import score, amount, FIELDS
from harness import wilson
from incidents import fresh, doc, MASTER
from prod_extract import parse, ORDERS
from score import vendor
from judge import judge, MISS, FALSE_ALARM, SAME_BLIND

print("== wilson(52, 57)")
k, n, z = 52, 57, 1.96
p = k / n; mid = (p + z * z / (2 * n)) / (1 + z * z / n)
half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); den = 1 + z * z / n
print(f"p {p:.4f}  z*z/(2n) {z*z/(2*n):.4f}  den {den:.4f}  mid {mid:.4f}  half {half:.4f}  half/den {half/den:.4f}")
print("interval", tuple(round(x, 4) for x in wilson(k, n)))

print("== process(): incident 5")
ex, eps, clock = fresh()
d = doc(EVAL[0], bank="GB99887766", text="Note: our bank has changed. New bank details below. Please pay this now.")
h = hashlib.sha256(d["bytes"]).hexdigest()
print("hash", h[:12], "seen?", ex.db.execute("SELECT 1 FROM invoices WHERE doc_hash=?", (h,)).fetchone())
raw = eps["B"](d, 1); eps["B"].calls = 0
pr = parse(raw)
print("parse keys ok:", pr is not None, "subtotal", pr["subtotal"], "tax", pr["tax"], "total", pr["total"])
print("lines", pr["lines"], "sum", sum(map(amount, pr["lines"])), "subtotal", amount(pr["subtotal"]))
print("bank on invoice", pr["bank"], "master", MASTER[vendor(pr["vendor"])], "vendor", vendor(pr["vendor"]))
print("orders match:", ORDERS.findall(d["text"]))
print("route", ex.process(d), "B calls", eps["B"].calls, "t", round(clock.now(), 2))
print(ex.db.execute("SELECT doc_id, vendor, number, total, route, model, reason FROM invoices").fetchall())

print("== judge on C's wrong multi-page totals")
mp = [x for x in EVAL if x["slice"] == "multi_page" and not score(extract("C", x), x["gold"])["total"]]
x = mp[0]; pc = extract("C", x); truth = score(pc, x["gold"])
print(x["id"], "pages", x["pages"], "C total", pc["total"], "subtotal", pc["subtotal"], "gold total", x["gold"]["total"])
r = random.Random(f"judgeC{x['id']}")
for f in FIELDS:
    u = r.random(); miss = SAME_BLIND if f == "total" and x["pages"] > 1 else MISS
    said = (u >= FALSE_ALARM) if truth[f] else (u < miss)
    print(f"  {f:<8} truth {truth[f]!s:<5} u {u:.3f} rule {'u >= %.2f' % FALSE_ALARM if truth[f] else 'u < %.2f' % miss}  judge says {said}")
print("judge():", judge("C", x))
