from dataclasses import dataclass

@dataclass
class Offer:                     # one extracted offer, with the evidence it came from
    url: str; fetched_at: str; snippet: str
    gtin: str | None; strength_mg: int | None; pack: int | None; price: float; currency: str

def identity(o, item):
    """The price field can be right and the product wrong: check identity before the price."""
    if o.gtin:
        return "match" if o.gtin == item["gtin"] else "reject: GTIN differs"
    if (o.strength_mg, o.pack) != (item["strength_mg"], item["pack"]):
        return "reject: variant differs"
    return "review: attributes match, no GTIN"

def per_tablet(o):
    return round(o.price / o.pack, 4)

item = {"gtin": "05012345678900", "strength_mg": 500, "pack": 32}
offers = [
    Offer("pharm-a.example/p/118", "2027-01-10T08:00Z", "Paracetamol 500 mg 32 tablets  £3.20",
          "05012345678900", 500, 32, 3.20, "GBP"),
    Offer("pharm-b.example/p/9", "2027-01-10T08:02Z", "Paracetamol 500 mg 16 tablets  £1.90",
          None, 500, 16, 1.90, "GBP"),
    Offer("pharm-c.example/x/77", "2027-01-10T08:05Z", "Paracetamol Extra 500mg 32 caplets £2.95",
          None, 500, 32, 2.95, "GBP"),
]
for o in offers:
    verdict = identity(o, item)
    price = "" if verdict.startswith("reject") else f"{per_tablet(o)} {o.currency}/tablet"
    print(f"{o.url:22} {verdict:34} {price}")
