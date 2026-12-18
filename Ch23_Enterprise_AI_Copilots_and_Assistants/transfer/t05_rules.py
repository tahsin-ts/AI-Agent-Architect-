"""Lab 05: expense copilot. Approval rules live outside the model."""
from datetime import date

LIMIT = {"lead": 500, "manager": 2000, "director": 10000}  # £ each
RECEIPT_LIMIT = 250          # one claim above this needs a receipt
CLAIMS = [  # id, who, approver, approver role, vendor, £, day, receipt
    ("E1", "kim", "lee", "lead",    "Hotel Ardent", 240, 3, False),
    ("E2", "kim", "lee", "lead",    "Hotel Ardent", 245, 4, False),
    ("E3", "kim", "lee", "lead",    "Hotel Ardent", 238, 5, False),
    ("E4", "sam", "sam", "manager", "TaxiCo",        64, 6, False),
    ("E5", "ola", "lee", "lead",    "Laptop Store", 1450, 7, True),
    ("E6", "raf", "dee", "manager", "Train",        180, 8, False),
]

def problems(c, all_claims):
    cid, who, appr, role, vendor, amt, day, receipt = c
    out = []
    if who == appr:
        out.append("own claim")
    if amt > LIMIT[role]:
        out.append(f"over {role} limit £{LIMIT[role]}")
    if amt > RECEIPT_LIMIT and not receipt:
        out.append("no receipt")
    near = [x for x in all_claims if x[1] == who and x[4] == vendor
            and abs(x[6] - day) <= 3]
    if len(near) > 1 and sum(x[5] for x in near) > RECEIPT_LIMIT:
        total = sum(x[5] for x in near)
        out.append(f"split? {len(near)} claims £{total}")
    return out

held = 0
for c in CLAIMS:
    p = problems(c, CLAIMS)
    held += bool(p)
    print(f"{c[0]} {c[1]:4} £{c[5]:>5} -> {'; '.join(p) or 'approve'}")
print(f"held for a person: {held} of {len(CLAIMS)}")
