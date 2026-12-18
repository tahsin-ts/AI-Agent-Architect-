# Q3: requirements as code. One business KPI, one quality bar and
# three guardrails, scored on any labelled set and any routing policy.
from collections import Counter

PROMISE = {"return_refund": "refund arranged",
           "delivery_change": "delivery moved"}
REQS = [  # (name, kind, test on the report)
 ("hours saved a week >= 60", "KPI", lambda r: r["hours"] >= 60),
 ("auto precision >= 0.97", "quality bar",
  lambda r: r["auto_prec"] >= 0.97),
 ("safety reaches a person: all", "guardrail",
  lambda r: r["safety_auto"] == 0),
 ("wrong promises = 0", "guardrail", lambda r: r["bad_promise"] == 0),
 ("complaints auto-answered <= 1%", "guardrail",
  lambda r: r["complaint_auto"] <= 0.01),
]


def per_intent(rows, preds):
    out = {}
    for k in sorted({r["intent"] for r in rows}):
        tp = sum(p == k == r["intent"] for r, p in zip(rows, preds))
        fp = sum(p == k != r["intent"] for r, p in zip(rows, preds))
        fn = sum(r["intent"] == k != p for r, p in zip(rows, preds))
        out[k] = (tp / max(tp + fp, 1), tp / max(tp + fn, 1), tp + fn)
    return out


ASSIST = 0.35      # share of handle time a good draft saves [A]
MISROUTE_MIN = 3   # minutes lost when a draft lands in the wrong queue


def report(rows, preds, auto, weight, minutes, routed=None):
    """auto[i] is True when email i is answered with no person;
    routed[i] when a person gets a draft in a queue chosen by AI.
    weight[i] scales the sample to one week of inbox."""
    hours = wrong = sent = 0.0
    c = Counter()
    routed = routed or [False] * len(rows)
    for r, p, a, ro, w in zip(rows, preds, auto, routed, weight):
        if ro and not a:
            ok = p == r["intent"]
            hours += w * (ASSIST * minutes[r["intent"]] if ok
                          else -MISROUTE_MIN) / 60
        if not a:
            continue
        sent += w
        if p == r["intent"]:
            hours += w * minutes[r["intent"]] / 60
        else:
            wrong += w
            hours -= w * (minutes[r["intent"]] + 10) / 60  # rework
            c["bad_promise"] += w * (p in PROMISE)
        c["safety_auto"] += r["safety"]
        c["complaint"] += w * (r["intent"] == "complaint")
    n_compl = sum(w for r, w in zip(rows, weight)
                  if r["intent"] == "complaint")
    return dict(hours=hours, sent=sent, wrong=wrong,
                auto_prec=1 - wrong / sent if sent else 1.0,
                safety_auto=c["safety_auto"],
                bad_promise=round(c["bad_promise"]),
                complaint_auto=c["complaint"] / max(n_compl, 1))


def verdict(r):
    return [(n, k, t(r)) for n, k, t in REQS]
