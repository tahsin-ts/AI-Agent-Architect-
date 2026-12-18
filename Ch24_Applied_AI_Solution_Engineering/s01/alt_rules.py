# 5.8 alternative: rules first, no model. Keyword rules choose the
# queue; only a plain "where is my order" with one order number is
# answered automatically. Scored on the same held-out half as Q5.
import re
from collections import Counter
from data import load_db, HANDLE
from mock_model import classify
from poc import SAFETY, ORDER, strip_quoted, reply, run, route
from run_eval import weights
import metrics

RULES = [  # checked in order; first match wins
 ("complaint", r"\b(unhappy|rude|not good enough|poor)\b"),
 ("return_refund", r"\b(return|refund|send back|faulty)\b"),
 ("invoice_query", r"\b(invoice|vat|charged|late fee)\b"),
 ("quote_request", r"\b(quote|price up|price please)\b"),
 ("delivery_change", r"\b(move delivery|drop address|hold order)\b"),
 ("tech_question", r"\b(rated|suits|max cable|kw)\b"),
 ("order_status", r"\b(where is|when will|tracking|dispatched)\b"),
]
PRICE_PER_1K = 0.003    # [A] model price per 1,000 tokens, USD


def rule_route(email):
    body = strip_quoted(email["body"])
    if SAFETY.search(body):
        return "other", "person-now"
    hits = [k for k, rx in RULES if re.search(rx, body, re.I)]
    if not hits:
        return "other", "person"
    k = hits[0]
    if k == "order_status" and len(hits) == 1:
        found = ORDER.findall(body)
        if len(found) == 1 and reply(found[0]):
            return k, "send"
    return k, "route"


def hybrid(email, pol):
    """Model where the eval set proved it; rules everywhere else."""
    m = route(email, pol)
    if m[1] in ("send", "route", "person-now"):
        return m
    return rule_route(email)


def score(test, out, w):
    auto = [lv == "send" for _, lv in out]
    routed = [lv == "route" for _, lv in out]
    return metrics.report(test, [i for i, _ in out], auto, w, HANDLE,
                          routed)


if __name__ == "__main__":
    db = load_db()
    pol, q5_out, test, q5 = run(db)
    w = weights(db, test)
    rules = score(test, [rule_route(r) for r in test], w)
    hyb = score(test, [hybrid(r, pol) for r in test], w)
    tok = sum(classify(r["body"])[2] for r in test) / len(test)
    cost = 2100 * tok / 1000 * PRICE_PER_1K
    rows = (("model (Q5)", q5, cost), ("rules", rules, 0),
            ("hybrid", hyb, cost))
    for name, rep, c in rows:
        ok = sum(o for *_, o in metrics.verdict(rep))
        print(f"{name:<11} auto {rep['sent']:4.0f}/wk  wrong "
              f"{rep['wrong']:4.1f}  hours {rep['hours']:3.0f}  "
              f"model ${c:5.2f}/wk  reqs {ok}/5")
    print("queue chosen correctly (routed emails only):")
    for name, out in (("model", q5_out),
                      ("rules", [rule_route(r) for r in test]),
                      ("hybrid", [hybrid(r, pol) for r in test])):
        rt = [(i, r) for (i, lv), r in zip(out, test) if lv == "route"]
        good = sum(i == r["intent"] for i, r in rt)
        print(f"  {name:<6} {good}/{len(rt)} = {good/len(rt):.0%}")
