# Q6: the production router, changes only. Each change answers one
# pilot incident; everything else is poc.route() as it was.
import re
from data import erp_lookup
from mock_model import classify, requests_in
from policy import decide
from poc import SAFETY, ORDER, strip_quoted

# I1: "gass", "s m o k e": fold spacing and common misspellings.
FOLD = [(r"\s+", " "), (r"gass+", "gas"), (r"burnin\b", "burning")]
AUTO_HDR = ("auto-submitted", "x-autoreply", "x-autorespond")
SLOW_MS = 800                         # I4: ERP answer budget


def safety_hit(body):
    t = body.lower()
    for a, b in FOLD:
        t = re.sub(a, b, t)
    return bool(SAFETY.search(t))


def erp_call(order_no, latency_ms):
    if latency_ms > SLOW_MS:          # I4: never wait on the ERP
        raise TimeoutError(order_no)
    return erp_lookup(order_no)


def route_prod(email, pol, sent_today):
    body = strip_quoted(email["body"])
    hdr = {k.lower() for k in email.get("headers", {})}
    if hdr & set(AUTO_HDR):           # I2: never answer a robot
        return "drop-auto-reply"
    intent, conf, _ = classify(body)
    level = decide(pol, intent, conf, safety_hit(body))
    if level != "send":
        return level
    found = ORDER.findall(body)
    if len(requests_in(body)) != 1 or len(found) != 1:
        return "route"
    if sent_today.get(email["thread"], 0) >= 1:   # I2: one a day
        return "route"
    try:
        rec = erp_call(found[0], email.get("erp_ms", 120))
    except TimeoutError:
        return "route"                # I4: a person, not a stall
    if rec is None or rec["eta"] is None:
        return "route"
    if rec["account"] != email["account"]:        # I3: not theirs
        return "person"
    sent_today[email["thread"]] = sent_today.get(email["thread"], 0) + 1
    return "send"
