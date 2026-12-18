# Step 7: replay all twelve weeks of inbox (25,200 emails) through
# five designs and count what each would have done to the team.
from data import load_db, HANDLE
from mock_model import classify
from poc import run, route
from alt_rules import hybrid, PRICE_PER_1K
from run_eval import POC_AUTO
import metrics

KEYS = "id week body intent multi fwd attach lang safety".split()


def designs(pol):
    def poc(r):
        p = classify(r["body"])[0]
        return p, ("send" if p in POC_AUTO else "person")
    def assist(r):
        return classify(r["body"])[0], "route"
    return [("no AI", lambda r: ("other", "person"), 0),
            ("POC auto-send", poc, 1),
            ("assist only", assist, 1),
            ("gated (Q5)", lambda r: route(r, pol), 1),
            ("gated + rules", lambda r: hybrid(r, pol), 1)]


if __name__ == "__main__":
    db = load_db()
    pol = run(db)[0]
    inbox = [dict(zip(KEYS, x)) for x in db.execute(
        f"SELECT {','.join(KEYS)} FROM emails ORDER BY id")]
    tok = sum(classify(r["body"])[2] for r in inbox)
    print(f"{'design':<14} {'h/wk':>5} {'auto/wk':>7} {'prec':>6} "
          f"{'wrong':>6} {'safety':>6} {'compl%':>6} {'$model':>6}")
    for name, fn, uses_model in designs(pol):
        out = [fn(r) for r in inbox]
        auto = [lv == "send" for _, lv in out]
        routed = [lv == "route" for _, lv in out]
        rep = metrics.report(inbox, [p for p, _ in out], auto,
                             [1.0] * len(inbox), HANDLE, routed)
        cost = uses_model * tok / 1000 * PRICE_PER_1K
        print(f"{name:<14} {rep['hours']/12:5.0f} "
              f"{rep['sent']/12:7.0f} {rep['auto_prec']:6.1%} "
              f"{rep['wrong']:6.0f} {rep['safety_auto']:6.0f} "
              f"{rep['complaint_auto']:6.1%} {cost:6.0f}")
