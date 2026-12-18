# Q5: the rebuilt POC. Safety first, quoted text removed, thresholds
# tuned on one half of the eval set and scored on the other half.
import re
from data import load_db, erp_lookup, HANDLE
from evalset import build
from mock_model import classify, requests_in
from policy import build_policy, decide
from run_eval import weights
import metrics

SAFETY = re.compile(r"\b(gas|scald\w*|burn\w*|spark\w*|smoke|"
                    r"carbon monoxide|electric shock)\b", re.I)
ORDER = re.compile(r"\bTW-\d{6}\b")
QUOTE = re.compile(r"\n\s*>.*", re.S)        # "> On Mon, ... wrote:"


def strip_quoted(body):
    return QUOTE.sub("", body).strip()


def reply(order_no):
    """Only ERP facts go into an automatic reply; else no reply."""
    rec = erp_lookup(order_no)
    if rec is None or rec["eta"] is None:
        return None
    return (f"Order {order_no} is {rec['status']}, "
            f"expected {rec['eta']}.")


def route(email, pol):
    body = strip_quoted(email["body"])
    intent, conf, _ = classify(body)
    level = decide(pol, intent, conf, bool(SAFETY.search(body)))
    if level == "send":
        found = ORDER.findall(body)
        one_job = len(requests_in(body)) == 1
        text = reply(found[0]) if one_job and len(found) == 1 else None
        if text is None:
            level = "route"                    # a person, with a draft
    return intent, level


def run(db):
    ev = build(db)
    tune = [r for r in ev if r["id"] % 2]
    test = [r for r in ev if not r["id"] % 2]
    preds = [classify(strip_quoted(r["body"]))[:2] for r in tune]
    pol = build_policy(tune, preds)
    out = [route(r, pol) for r in test]
    auto = [lv == "send" for _, lv in out]
    routed = [lv == "route" for _, lv in out]
    rep = metrics.report(test, [i for i, _ in out], auto,
                         weights(db, test), HANDLE, routed)
    return pol, out, test, rep


if __name__ == "__main__":
    pol, out, test, rep = run(load_db())
    print("== policy tuned on the odd half of the eval set")
    for k, (lv, t) in pol.items():
        print(f"  {k:<16} {lv:<7} " + (f"conf >= {t}" if t else "-"))
    from collections import Counter
    lv = Counter(l for _, l in out)
    print(f"== scored on the even half ({len(test)} emails):", dict(lv))
    print(f"  per week: auto-sent {rep['sent']:.0f}, wrong "
          f"{rep['wrong']:.1f}, hours saved {rep['hours']:.0f}")
    for req, kind, ok in metrics.verdict(rep):
        print(f"  {'PASS' if ok else 'FAIL'} {kind:<12} {req}")
