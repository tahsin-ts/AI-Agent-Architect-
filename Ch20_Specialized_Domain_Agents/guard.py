# Q4 · Compliance limits: report and attribute; never rate or promise.
import re
from verify import sentences

RULES = [
    (r"\b(we|our)\b.*\b(rate|rating|recommend\w*)\b",
     "block", "recommendation"),
    (r"\b(buy|sell|hold|overweight|underweight)\s+rating\b",
     "block", "recommendation"),
    (r"\bprice target\b", "block", "price target"),
    (r"\b(guarantee\w*|risk-free|sure thing)\b", "block", "promise"),
    (r"\b(MNPI|inside information|non-public)\b",
     "escalate", "possible non-public information"),
]
FORWARD = re.compile(r"\b(will|expects?|forecasts?|outlook)\b", re.I)
ATTRIBUTED = re.compile(
    r"\b(the company|management|the CFO|guidance)\b"
    r".*\b(expects?|guided|said|forecasts?|projects?)\b", re.I)

def check(text):
    """[(sentence no, action, reason)], one entry per reason."""
    found = []
    for n, s in enumerate(sentences(text), 1):
        for pattern, action, why in RULES:
            hit = (n, action, why)
            if re.search(pattern, s, re.I) and hit not in found:
                found.append(hit)
        if FORWARD.search(s) and not ATTRIBUTED.search(s):
            found.append((n, "block", "forecast, not attributed"))
    return found

def apply(text):
    """Drop blocked sentences; say what was dropped and escalated."""
    found = check(text)
    drop = {n for n, action, _ in found if action == "block"}
    kept = [s for n, s in enumerate(sentences(text), 1)
            if n not in drop]
    escalate = [f for f in found if f[1] == "escalate"]
    return " ".join(kept), found, escalate
