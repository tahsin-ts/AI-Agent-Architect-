TRANSIENT = ("ETIMEDOUT", "HTTP 503")

def classify(result):
    if result["ok"]: return "pass"
    if result["kind"] == "locator": return "heal-locator"     # may heal: same role, label and purpose only
    if result["kind"] == "assertion": return "defect"         # never healed, never retried
    if any(t in result["detail"] for t in TRANSIENT): return "transient"
    return "unknown"

def assert_outcome(stored, expected):
    """Check the business outcome read back from the booking API, not that a page loaded."""
    return [f"{k}: got {stored.get(k)!r}, want {v!r}" for k, v in expected.items() if stored.get(k) != v]

def run(step, retries=2, log=print):
    for attempt in range(retries + 1):
        r = step(attempt)
        c = classify(r)
        if c != "transient": return c, attempt
        log(f"  attempt {attempt}: transient ({r['detail']}), retrying")
    return "transient-exhausted", attempt

expected = {"passenger": "A. Rahman", "fare": "ECO-FLEX", "baggage_kg": 46}
good = {"passenger": "A. Rahman", "fare": "ECO-FLEX", "baggage_kg": 46}
mutant = dict(good, baggage_kg=23)                 # seeded fault: the allowance of the cheaper fare
print("good build:", assert_outcome(good, expected) or "ok")
print("mutant caught:", assert_outcome(mutant, expected))

def payment_step(attempt):                          # sandbox times out once, then answers
    if attempt == 0:
        return {"ok": False, "kind": "network", "detail": "payment sandbox ETIMEDOUT after 30s"}
    problems = assert_outcome(good, expected)
    return {"ok": not problems, "kind": "assertion", "detail": "; ".join(problems)}
print("payment test:", run(payment_step))
print("wrong allowance:", run(lambda a: {"ok": False, "kind": "assertion", "detail": "baggage_kg"}))
