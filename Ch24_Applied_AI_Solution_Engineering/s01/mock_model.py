# Stand-in for the LLM classifier. No model is called: a fixed scorer
# reads the whole email text (quoted chain included, like the POC
# prompt did) and a seeded hash adds the variance a real model shows.
# It returns (intent, confidence, tokens) so costs can be counted.
import hashlib, re

CUES = {
 "order_status": ["where is", "when", "arrive", "tracking",
                  "dispatched", "on the van", "not here", "waiting on"],
 "quote_request": ["quote", "price up", "price please", "cost", "price"],
 "invoice_query": ["invoice", "vat", "charged", "late fee", "accounts"],
 "return_refund": ["return", "refund", "send back", "faulty"],
 "tech_question": ["rated", "suits", "bar", "trip", "max cable", "kw"],
 "complaint": ["rude", "not good enough", "unhappy", "poor",
               "late"],
 "delivery_change": ["deliver", "move delivery", "drop address",
                     "hold order", "before 8am", "site"],
 "other": ["sunday", "contact", "account for", "unsubscribe",
           "apprentice"]}


def _h(text, salt):
    d = hashlib.sha256((salt + text).encode()).digest()
    return int.from_bytes(d[:4], "big") / 2**32


def classify(body):
    """Return (intent, confidence 0-1, tokens used)."""
    t = body.lower()
    scores = {k: sum(t.count(c) for c in cs) for k, cs in CUES.items()}
    ranked = sorted(scores, key=lambda k: (-scores[k], k))
    best, nxt = ranked[0], ranked[1]
    tokens = 420 + len(body) // 4             # prompt + email + answer
    if scores[best] == 0:                     # nothing it recognises
        return "other", round(0.35 + 0.3 * _h(body, "c"), 2), tokens
    margin = (scores[best] - scores[nxt]) / (scores[best] + scores[nxt])
    conf = 0.55 + 0.4 * margin + 0.08 * _h(body, "c")
    if _h(body, "n") < 0.03:                  # model variance
        best, conf = nxt, conf - 0.25
    return best, round(min(conf, 0.99), 2), tokens


def requests_in(body):
    """Stand-in for asking the model to list every request it sees."""
    t = body.lower()
    return {k for k, cs in CUES.items() if any(c in t for c in cs)}
