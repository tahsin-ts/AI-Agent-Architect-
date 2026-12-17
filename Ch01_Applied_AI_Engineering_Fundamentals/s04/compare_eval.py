# Step 5.7 runner: gold file against the judge, on the same 400 invoices. The judge is a mock (judge.py).
from invoices import EVAL
from models import MODELS
from harness import evaluate, summary
from judge import estimate, judge
from choose import gate

GOLD_MIN = 4.0           # [A] minutes for an AP clerk to check one invoice by hand
CLERK = 32.0             # [A] $ an hour, loaded
JUDGE_USD = 0.012        # [A] $ a judged invoice (large model, two pages on average)
SL = ["clean", "scanned", "eu_format", "multi_page", "credit_note"]

if __name__ == "__main__":
    G = {m: summary(m, evaluate(m, EVAL)) for m in MODELS}
    J = {m: estimate(m, EVAL) for m in MODELS}
    print("all five fields right, by type: gold / judge")
    for m in MODELS:
        print(f"   {m}  " + "  ".join(f"{s} {G[m]['slices'][s]:.1%}/{J[m][s]:.1%}" for s in SL))
    for m in MODELS:
        js = sum(J[m][s] * sum(d['slice'] == s for d in EVAL) for s in SL) / len(EVAL)
        print(f"   {m} overall: gold {G[m]['acc']:.1%}, judge {js:.1%}")
    jb = {"slices": J["B"]}; jc = {"slices": J["C"]}
    print("release gate C replacing B, gold:", gate(G["C"], G["B"]))
    print("release gate C replacing B, judge:", gate(jc, jb))
    mp = [d for d in EVAL if d["slice"] == "multi_page"]
    wrong_total = [d for d in mp if not __import__("score").score(__import__("models").extract("C", d), d["gold"])["total"]]
    missed = sum(judge("C", d)["total"] for d in wrong_total)
    print(f"C's wrong multi-page totals: {len(wrong_total)}; the judge called {missed} of them right")
    gold_cost = len(EVAL) * GOLD_MIN / 60 * CLERK
    print(f"cost: gold file once {len(EVAL)} x {GOLD_MIN:.0f} min = {len(EVAL) * GOLD_MIN / 60:.1f} h = ${gold_cost:,.0f}, then $0 a run;"
          f" judge ${len(EVAL) * JUDGE_USD:.2f} a run of 400, ${200 * 30 * JUDGE_USD:,.0f}/month to judge 200 invoices a day")
