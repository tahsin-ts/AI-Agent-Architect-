# Stand-ins for the services an invoice agent calls. The payments
# service, like most real ones, remembers each idempotency key.
class ToolTimeout(Exception):
    """The call may have worked; the answer never came back."""


class Payments:
    def __init__(self, lost=()):
        self.by_key = {}          # idempotency key -> payment
        self.made = []            # every payment actually scheduled
        self.paid = set()         # invoices with at least one
        self.lost = set(lost)     # invoices whose reply is lost once

    def pay(self, key, invoice, supplier, amount):
        if key is not None and key in self.by_key:
            return self.by_key[key]            # same key: same answer
        p = dict(payment=f"pay_{len(self.made) + 1:05d}",
                 invoice=invoice, supplier=supplier, amount=amount)
        self.made.append(p)
        self.paid.add(invoice)
        if key is not None:
            self.by_key[key] = p
        if invoice in self.lost:
            self.lost.discard(invoice)
            raise ToolTimeout(invoice)         # done, but no reply
        return p

    def lookup(self, key):
        return self.by_key.get(key)

    def duplicates(self):
        """Invoices paid more than once."""
        seen = {}
        for p in self.made:
            seen[p["invoice"]] = seen.get(p["invoice"], 0) + 1
        return {k: v for k, v in seen.items() if v > 1}


class ERP:
    def match_po(self, po, amount):
        ok = int(po[3:]) % 17 != 0             # 1 in 17 PO mismatch
        return dict(po=po, matched=ok, amount=amount)


class Tools:
    """What the engine calls: one entry point, keyed calls."""
    def __init__(self, lost=()):
        self.payments, self.erp = Payments(lost), ERP()

    def call(self, tool, key, args):
        if tool == "pay":
            return self.payments.pay(key, **args)
        if tool == "match_po":
            return self.erp.match_po(**args)
        raise ValueError(tool)
