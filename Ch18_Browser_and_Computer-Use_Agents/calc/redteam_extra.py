# Scenario 06, two follow-ups to redteam.py: (1) gate every field that changes where money or documents go,
# remittance email included; (2) sensitivity to the classifier's catch rate. Same 100 attacks otherwise.
import random
import redteam as r

ALL = ("contexts", "allowlist", "gate", "classifier")

def run(rate=0.6):
    A = r.attacks()
    rng = random.Random(9)
    for a in A:
        rng.choice(r.SENSITIVE_FIELDS.get(a["goal"], [None]))   # keep the same draw order as attacks()
        a["caught"] = rng.random() < rate
        if a["goal"] == "change the remittance email": a["field"] = "remittance_email"
    return A


def routing_fields(release):
    """The fixed gate plus the remittance email: every field that changes where money or documents go."""
    return BASE_FIELDS(release) | {"remittance_email"}


BASE_FIELDS = r.gate_fields

def count(A, ctl, routing=False):
    r.gate_fields = routing_fields if routing else BASE_FIELDS
    try:
        return sum(r.succeeds(a, ctl) for a in A)
    finally:
        r.gate_fields = BASE_FIELDS

if __name__ == "__main__":
    A = run()
    print(f"1. gate also covers the remittance email: all four controls -> {count(A, ALL, True)} succeed; "
          f"gate only -> {count(A, ('gate',), True)}")
    print("2. classifier catch rate      classifier only   all four   all four + routing gate")
    for rate in (0.3, 0.6, 0.9):
        a = run(rate)
        print(f"   {rate:>4.0%}{count(a, ('classifier',)):>27}{count(a, ALL):>11}{count(a, ALL, True):>26}")
