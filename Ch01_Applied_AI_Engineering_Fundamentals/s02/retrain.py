# Q3. Can the confidence be trusted? Then teach naive Bayes the
# new carrier's codes from the LLM's labels (distillation).
from classic import NaiveBayes
from cascade import multi_clause, run
import mock_llm

BUCKETS = [(0.99, 1.01), (0.95, 0.99), (0.80, 0.95), (0.0, 0.80)]

def calibration(nb, notes):
    """Per confidence bucket: (lo, hi, notes, accuracy)."""
    one = [n for n in notes if not multi_clause(n["text"])]
    out = []
    for lo, hi in BUCKETS:
        b = []
        for n in one:
            lab, conf = nb.predict(n["text"])
            if lo <= conf < hi:
                b.append(lab == n["label"])
        acc = sum(b) / len(b) if b else None
        out.append((lo, min(hi, 1.0), len(b), acc))
    return out

def llm_labels(notes):
    """What the LLM said, wrong labels included, as in
    production: nobody checks every label."""
    return [{**n, "label": mock_llm.classify(n)} for n in notes]

def distil(train, week1, guard, slack=0.005):
    """Retrain on old data plus LLM labels; keep the new
    model only if the guard set does not get worse."""
    old = NaiveBayes().fit(train)
    new = NaiveBayes().fit(train + llm_labels(week1))
    before = run(guard, old)[0]
    after = run(guard, new)[0]
    ok = after >= before - slack
    return (new if ok else old), before, after, ok
