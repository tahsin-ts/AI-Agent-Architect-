# Steps 5.1-5.3 runner: the demo set, the 400-invoice set, the checks without gold, the hard rules,
# the choice and the release gate. The three models are mocks (models.py). Writes nothing.
import sys
from invoices import DEMO, EVAL
from models import MODELS, extract
from score import score, amount, date, vendor, FIELDS
from harness import evaluate, summary, wilson
from choose import verified, passes, choose, gate, NEED

SL = ["clean", "scanned", "eu_format", "multi_page", "credit_note"]

def q1():
    print("Q1 · the demo set (20 clean invoices): all five fields right")
    for m in MODELS:
        raw = sum(all(score(extract(m, d), d["gold"], naive=True).values()) for d in DEMO)
        good = sum(all(score(extract(m, d), d["gold"]).values()) for d in DEMO)
        print(f"   {m} {MODELS[m]['name']:<30} raw strings {raw:>2}/20   normalised {good:>2}/20")
    d = DEMO[0]; p = extract("B", d)
    print("   dry run, B on", d["id"])
    for f in FIELDS:
        g = d["gold"][f]
        norm = {"vendor": vendor, "number": str.upper, "date": date, "total": amount, "currency": str.upper}[f](p[f])
        print(f"     {f:<8} model {p[f]!r:<24} -> {str(norm):<20} gold {str(g):<20} {score(p, d['gold'])[f]}")

def q2(S):
    print("Q2 · 400 invoices, last quarter's mix (per type: share of invoices with all five fields right)")
    print("   model  all fields (95% CI)      " + "  ".join(f"{s:>11}" for s in SL))
    for m, s in S.items():
        print(f"   {m}      {s['acc']:6.1%} ({s['ci'][0]:.1%}-{s['ci'][1]:.1%})  "
              + "  ".join(f"{s['slices'][x]:>11.1%}" for x in SL))
    print("   by field: " + "; ".join(f"{m} " + " ".join(f"{f} {v:.1%}" for f, v in s["field"].items())
                                     for m, s in S.items()))
    n = sum(d["slice"] == "multi_page" for d in EVAL); k = round(S["B"]["slices"]["multi_page"] * n)
    lo, hi = wilson(k, n)
    print(f"   B on multi-page: {k}/{n}, 95% CI {lo:.1%}-{hi:.1%} (one slice, so the interval is wide)")

def q3(S):
    print("Q3 · checks without gold, then the hard rules")
    print("   model  p95 latency  $/month  auto-posted  auto-posted: total right  all fields right")
    for m, s in S.items():
        print(f"   {m}      {s['p95']:5.1f} s   {s['month']:>8,.0f}  {s['auto_rate']:>10.1%}"
              f"  {s['total_acc']:>24.2%}  {s['auto_acc']:>15.1%}")
    for m, s in S.items():
        why = passes(s); print(f"   {m}: {'PASS' if not why else 'OUT - ' + '; '.join(why)}")
    best = choose(S.values())
    print(f"   chosen: {best['model']} ({MODELS[best['model']]['name']}), ${best['month']:,.0f}/month")
    print("   release gate, C replacing B next quarter:", "BLOCK" if gate(S["C"], S["B"]) else "pass")
    for line in gate(S["C"], S["B"]): print("     ", line)
    caught = [d for d in EVAL if not all(score(extract("B", d), d["gold"]).values())]
    held = sum(not verified(extract("B", d)) for d in caught)
    print(f"   B's {len(caught)} wrong invoices: {held} stopped by the checks, {len(caught) - held} auto-posted")
    print("   dry run of verified() on four B outputs:")
    picks = [EVAL[0]] + [d for d in caught if not verified(extract("B", d))][:2] + \
            [d for d in caught if verified(extract("B", d))][:1]
    for d in picks:
        p = extract("B", d)
        s, t, tot = (amount(p[k]) for k in ("subtotal", "tax", "total"))
        print(f"     {d['id']} {d['slice']:<11} {p['subtotal']:>12} + {p['tax']:>10} = {p['total']:>12}?"
              f" {s + t == tot if None not in (s, t, tot) else 'unreadable'}; date {date(p['date'])};"
              f" number {p['number']} -> {'auto-post' if verified(p) else 'review'}")

if __name__ == "__main__":
    S = {m: summary(m, evaluate(m, EVAL)) for m in MODELS}
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part in ("q1", "all"): q1()
    if part in ("q2", "all"): q2(S)
    if part in ("q3", "all"): q3(S)
