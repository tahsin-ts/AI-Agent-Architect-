# 5.7 alternative: skip the audit and have an LLM relabel every row,
# then send only its disagreements with the stored label to people.
# The LLM is MOCKED (mock_llm below): no model runs here.
import random
from data import TOOLS

class MockLLM:
    """Returns the true tool, wrong 3% of the time on clear rows and
    45% on vague ones (the text does not say). Assumed numbers."""
    def __init__(self, seed=57, usd_per_row=0.0006):
        self.rng, self.cost, self.calls = random.Random(seed), \
            usd_per_row, 0

    def label(self, row):
        self.calls += 1
        miss = 0.45 if row.get("vague") else 0.03
        if self.rng.random() < miss:
            return self.rng.choice([t for t in TOOLS
                                    if t != row["true"]])
        return row["true"]

def llm_relabel(rows, llm):
    """Design B: the LLM's answer replaces every label."""
    for r in rows:
        r["tool"], r["label_src"] = llm.label(r), "llm"
    return {"llm_calls": llm.calls, "reviewed": 0}

def llm_then_review(rows, llm, review):
    """Design C: people check only rows where the LLM and the
    stored label disagree; agreement is taken as correct."""
    queue = [r for r in rows if llm.label(r) != r["tool"]]
    for r in queue:
        r["tool"], r["label_src"] = review(r), "review"
    return {"llm_calls": llm.calls, "reviewed": len(queue)}
