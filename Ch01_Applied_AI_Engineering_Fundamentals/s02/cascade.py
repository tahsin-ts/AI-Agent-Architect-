# Q2. Cascade: naive Bayes decides when it is sure; the LLM
# gets two-cause notes and anything naive Bayes is unsure of.
import re
import mock_llm

VOLUME = 3_500_000              # notes a month at Kestrel [A]
JOIN = re.compile(r",| then | and ")

def multi_clause(text):
    """Two clauses joined: the priority policy decides, so the
    cheap model must not."""
    return bool(JOIN.search(text))

def route(note, nb, threshold=0.95):
    """Return (label, who, confidence) for one note."""
    lab, conf = nb.predict(note["text"])
    if conf >= threshold and not multi_clause(note["text"]):
        return lab, "nb", conf
    return mock_llm.classify(note), "llm", conf

def run(rows, nb, threshold=0.95):
    """Accuracy, LLM share and LLM $ a note over rows."""
    if not rows:
        raise ValueError("no notes to score")
    ok = llm = 0
    spend = 0.0
    for n in rows:
        lab, who, _ = route(n, nb, threshold)
        ok += lab == n["label"]
        if who == "llm":
            llm += 1
            spend += mock_llm.cost(n)
    k = len(rows)
    return ok / k, llm / k, spend / k

def monthly(per_note):
    return per_note * VOLUME

def sweep(rows, nb, thresholds=(0.80, 0.90, 0.95, 0.99)):
    """Accuracy and cost at each threshold, to pick one."""
    return [(t, *run(rows, nb, t)) for t in thresholds]
