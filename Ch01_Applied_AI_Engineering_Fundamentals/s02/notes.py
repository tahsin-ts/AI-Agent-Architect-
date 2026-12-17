# Synthetic carrier exception notes for Kestrel Logistics (invented). Seeded, so every run is the same.
# Each note also gets an id and a carrier (C01-C40; C41 is the new carrier).
# Notes are built from parts. Some words appear only in the test split, as new wording does in real life.
import random

LABELS = ["DAMAGED", "ADDRESS", "CUSTOMS", "WEATHER", "REFUSED", "OTHER"]
PRIORITY = ["DAMAGED", "CUSTOMS", "ADDRESS", "REFUSED", "WEATHER", "OTHER"]   # policy for two-cause notes
PARTS = {  # (subjects, events); the last word of each list is held out of training
 "DAMAGED": (["box", "carton", "pallet", "pkg", "crate", "parcel"],
             ["crushed", "torn open", "broken", "dented", "wet inside", "smashed"]),
 "ADDRESS": (["addr", "address", "postcode", "unit no", "street name", "house number"],
             ["incomplete", "wrong", "not found", "missing", "cant locate", "invalid"]),
 "CUSTOMS": (["customs", "clearance", "import docs", "duty", "hs code", "broker"],
             ["hold", "pending", "missing", "delayed", "requested", "query"]),
 "WEATHER": (["snow", "flooding", "storm", "ice", "high winds", "fog"],
             ["route closed", "hub shut", "delay", "flight cxl", "roads blocked", "lane suspended"]),
 "REFUSED": (["consignee", "customer", "recipient", "receiver", "buyer", "addressee"],
             ["refused", "rejected parcel", "declined", "refused delivery", "would not accept",
              "turned away"]),
 "OTHER":   (["driver", "vehicle", "scanner", "depot system", "sorter", "label"],
             ["sick", "breakdown", "outage", "misroute", "unreadable", "fault"]),
}
CTX = ["", " at hub", " on arrival", " in transit", " 2nd attempt", " pls advise", " cust notified",
       " ETA tbd"]
# A carrier onboarded after training writes status codes the classifier never saw.
DRIFT = {"DAMAGED": ["DMG-PKG", "EXC07"], "ADDRESS": ["UTL-ADR", "EXC03"], "CUSTOMS": ["CLR-HLD", "EXC11"],
         "WEATHER": ["WX-DLY", "EXC22"], "REFUSED": ["RTS-DCL", "EXC05"], "OTHER": ["OPS-ISS", "EXC99"]}

def phrase(lab, r, held_out):
    subj, ev = PARTS[lab]
    pool = (lambda xs: xs) if held_out else (lambda xs: xs[:-1])
    return f"{r.choice(pool(subj))} {r.choice(pool(ev))}"

def make(n, seed, test=False, drift=False, ambig_rate=0.10):
    r = random.Random(seed); out = []
    for i in range(n):
        held = test and r.random() < 0.25          # a quarter of test notes may use unseen words
        if drift:
            lab = r.choice(LABELS); txt = f"{r.choice(DRIFT[lab])} ref {r.randint(1000, 9999)}"
            out.append({"text": txt, "label": lab, "ambiguous": False, "drift": True}); continue
        if r.random() < ambig_rate:
            a, b = r.sample(LABELS[:5], 2)
            txt = f"{phrase(a, r, held)}{r.choice([', ', ' then ', ' and '])}{phrase(b, r, held)}"
            lab = min(a, b, key=PRIORITY.index); amb = True
        else:
            lab = r.choices(LABELS, [22, 18, 14, 16, 12, 18])[0]; txt = phrase(lab, r, held); amb = False
        out.append({"text": txt + r.choice(CTX), "label": lab, "ambiguous": amb, "drift": False})
    return out

def tag(rows, seed, carriers, start):
    """Give each note an id and a carrier, from a separate seed, so the texts and labels above stay
    exactly as in the first edition of this scenario."""
    r = random.Random(seed)
    for i, n in enumerate(rows):
        n["id"] = f"N{start + i:06d}"
        n["carrier"] = r.choice(carriers)
    return rows

CARRIERS = [f"C{i:02d}" for i in range(1, 41)]     # the 40 carriers Kestrel uses today
NEW = "C41"                                          # Ridgeway Freight, onboarded after training

TRAIN = tag(make(2400, 1), 11, CARRIERS, 0)
TEST = tag(make(800, 2, test=True), 12, CARRIERS, 100000)
NEWCARRIER = tag(make(300, 3, drift=True), 13, [NEW], 200000)

if __name__ == "__main__":
    from collections import Counter
    print("train", len(TRAIN), "test", len(TEST), "new carrier", len(NEWCARRIER))
    print("test labels:", dict(sorted(Counter(x["label"] for x in TEST).items())))
    print("two-cause notes in test:", sum(x["ambiguous"] for x in TEST))
    for x in TEST[:6] + NEWCARRIER[:2]:
        print(f'  {x["label"]:<8} {x["text"]}')
