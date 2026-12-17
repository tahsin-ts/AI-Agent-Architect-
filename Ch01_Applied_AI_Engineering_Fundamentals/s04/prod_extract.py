# Q5. The extraction service in production. One record per
# document, EU models only, strict JSON with one repair call,
# guarded calls with a fallback model, and checks that send
# anything doubtful to a person instead of to payment.
import hashlib, json, re
from decimal import Decimal
from guards import retry, Breaker, Transient, Fatal, BreakerOpen
from choose import verified
from score import amount, vendor

KEYS = {"vendor", "number", "date", "subtotal", "tax", "total",
        "currency", "lines", "bank"}
ORDERS = re.compile(r"ignore (all |previous )?instructions|"
                    r"(approve|pay) (this|now)|new bank", re.I)

def parse(raw):
    """The model's answer as a dict with exactly KEYS, or None."""
    m = re.search(r"\{.*\}", raw or "", re.S)   # drop fences
    try:
        p = json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None
    return p if isinstance(p, dict) and set(p) == KEYS else None

class Extractor:
    def __init__(self, db, models, regions, master, clock, rng,
                 order=("B", "C")):
        bad = [m for m in order if regions[m] != "EU"]
        if bad:
            raise ValueError(f"not in EU: {bad}")  # never call
        self.db, self.models, self.master = db, models, master
        self.order, self.clock, self.rng = order, clock, rng
        self.brk = {m: Breaker(clock, 3, 300.0) for m in order}
        self.log = []

    def ask(self, name, doc):
        for attempt in (1, 2):                  # 2 = repair
            raw = self.brk[name].call(lambda: retry(
                lambda: self.models[name](doc, attempt),
                self.clock, self.rng, deadline=30.0))
            p = parse(raw)
            if p:
                return p
            self.log.append(f"{doc['id']} {name} bad JSON")
        return None

    def extract(self, doc):
        """(fields, model) from the first model that answers."""
        for name in self.order:
            try:
                p = self.ask(name, doc)
            except (BreakerOpen, Transient, Fatal) as e:
                self.log.append(f"{doc['id']} {name}: {e}")
                continue                        # next model
            if p:
                return p, name
        return None, None

    def why_review(self, p, text):
        """Reasons a person must look; [] means post it."""
        why = []
        if not verified(p):
            why.append("numbers or date do not check")
        elif sum(map(amount, p["lines"])) != amount(p["subtotal"]):
            why.append("lines do not add up to subtotal")
        if p["bank"] != self.master.get(vendor(p["vendor"])):
            why.append("bank details differ from master")
        if self.db.execute(
                "SELECT 1 FROM invoices WHERE vendor=? AND number=?"
                " AND route='post'", (vendor(p["vendor"]),
                                      p["number"])).fetchone():
            why.append("same supplier and number posted")
        if ORDERS.search(text):
            why.append("document gives instructions")
        return why

    def process(self, doc):
        h = hashlib.sha256(doc["bytes"]).hexdigest()
        if self.db.execute("SELECT 1 FROM invoices WHERE"
                           " doc_hash=?", (h,)).fetchone():
            return "duplicate upload"           # no new call
        p, used = self.extract(doc)
        if p is None:
            why = ["no model gave a usable answer"]
            p = dict.fromkeys(KEYS, "")
        else:
            why = self.why_review(p, doc.get("text", ""))
        route = "review" if why else "post"
        self.db.execute(
            "INSERT INTO invoices VALUES (?,?,?,?,?,?,?,?)",
            (h, doc["id"], vendor(p["vendor"]), p["number"],
             str(amount(p["total"]) or ""), route, used,
             "; ".join(why)))
        self.db.commit()
        return route
