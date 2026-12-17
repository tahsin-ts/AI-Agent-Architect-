# Step 5.6 debugging exercise. Week 6 in production: Dunmore Paper Mills moves to a three-page template
# whose page 1 ends 'Balance c/f' with a running total, and paper is zero-rated. The service as first
# shipped checked only subtotal + tax = total. Then the fix: the lines must add up to the subtotal.
from decimal import Decimal
from invoices import production
from incidents import fresh, doc, row
from prod_extract import Extractor
from choose import verified
from score import amount

class FirstShipped(Extractor):
    """The service before the fix: no line-sum check."""
    def why_review(self, p, text):
        return [w for w in super().why_review(p, text) if w != "lines do not add up to subtotal"]

def month(cls, seed=66):
    ex, eps, clock = fresh()
    ex.__class__ = cls
    docs = [doc(d) for d in production(1500, seed, cf_share=0.05)]
    for d in docs: ex.process(d)
    rows = {r[0]: r[1:] for r in ex.db.execute("SELECT doc_id, route, total, reason FROM invoices")}
    cf = [d for d in docs if d["template"] == "cf"]
    wrong = [d for d in docs if rows[d["id"]][0] == "post" and Decimal(rows[d["id"]][1] or "0") != d["gold"]["total"]]
    short = sum(d["gold"]["total"] - Decimal(rows[d["id"]][1]) for d in wrong)
    review = sum(r[0] == "review" for r in rows.values())
    return docs, cf, wrong, short, review, rows

if __name__ == "__main__":
    docs, cf, wrong, short, review, rows = month(FirstShipped)
    print(f"AS SHIPPED: {len(docs)} invoices, {len(cf)} on the new Dunmore template; review {review}"
          f" ({review / len(docs):.1%})")
    print(f"   posted with a wrong total: {len(wrong)}, all Dunmore: {all(d['template'] == 'cf' for d in wrong)};"
          f" underpaid £{short:,.2f}")
    print("   what the logs showed (posted, no reason to look):")
    for d in wrong[:3]:
        g = d["gold"]
        print(f"     {d['id']} {g['vendor']} posted total £{rows[d['id']][1]}; tax 0.00; check"
              f" {rows[d['id']][1]} + 0.00 = {rows[d['id']][1]} passed; Dunmore's statement says £{g['total']}"
              f" (page 1 'Balance c/f' £{g['carried']})")
    docs, cf, wrong, short, review, rows = month(Extractor)
    print(f"WITH THE LINE-SUM CHECK: review {review} ({review / len(docs):.1%}); posted with a wrong total:"
          f" {len(wrong)}; underpaid £{short:,.2f}")
    held = sum(rows[d["id"]][2] == "lines do not add up to subtotal" for d in cf)
    print(f"   Dunmore invoices held for 'lines do not add up to subtotal': {held} of {len(cf)}")
