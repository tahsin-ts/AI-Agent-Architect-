# Step 5.7, alternative: look the PO up before creating it.
# Works with an ERP that has no idempotency keys, but the search
# index trails the database by `lag` seconds.
class LaggyERP:
    def __init__(self, lag):
        self.lag, self.pos, self.calls = lag, [], 0
    def create_po(self, ref, vendor, amount, now):
        self.calls += 1
        po = f"PO-{1000 + len(self.pos)}"
        self.pos.append(dict(po=po, ref=ref, vendor=vendor,
                             amount=amount, at=now))
        return po
    def search(self, ref, now):
        self.calls += 1                   # a second API call
        hits = [p["po"] for p in self.pos
                if p["ref"] == ref and p["at"] + self.lag <= now]
        return hits[0] if hits else None

def issue_po_lookup(erp, thread, s, now):
    found = erp.search(thread, now)       # step 1: already there?
    if found is not None:
        return found, "found"
    po = erp.create_po(thread, s["vendor"], s["amount"], now)
    return po, "created"                  # step 2: make it
