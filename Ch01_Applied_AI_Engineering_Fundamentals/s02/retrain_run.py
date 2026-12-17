# Step 5.3 runner: the confidence check, then one retrain on the new carrier's first week.
from notes import TRAIN, TEST, NEWCARRIER
from classic import NaiveBayes
from cascade import run, monthly
from retrain import calibration, distil, llm_labels

nb = NaiveBayes().fit(TRAIN)
print("naive Bayes confidence vs accuracy, one-clause test notes:")
for lo, hi, k, a in calibration(nb, TEST):
    print(f"  conf {lo:.2f}-{hi:.2f}: {k:>3} notes, accuracy {a:6.1%}")
week1, later = NEWCARRIER[:150], NEWCARRIER[150:]
wrong = sum(a["label"] != b["label"] for a, b in zip(llm_labels(week1), week1))
print(f"week 1: {len(week1)} C41 notes labelled by the LLM ({wrong} wrong labels kept)")
a, s, c = run(later, nb)
print(f"before retraining, on the 150 later C41 notes: acc {a:.1%}  LLM share {s:.1%}  ${monthly(c):,.0f}/month")
new, before, after, ok = distil(TRAIN, week1, TEST)
print(f"guard (800 held-out notes): {before:.1%} -> {after:.1%}  {'KEEP new model' if ok else 'REJECT'}")
a, s, c = run(later, new)
print(f"after retraining, on the 150 later C41 notes:  acc {a:.1%}  LLM share {s:.1%}  ${monthly(c):,.0f}/month")
a, s, c = run(TEST, new)
print(f"and on the 800 held-out notes:                 acc {a:.1%}  LLM share {s:.1%}  ${monthly(c):,.0f}/month")
