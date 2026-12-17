# 5.7 Alternative: keep the LLM on every note, make each call
# cheap. A short zero-shot prompt and a cache by normalised
# text. Nothing to train, nothing to retrain.
from prod_labeler import norm
import mock_llm

SHORT = 300            # tokens: instructions only [A]
ERR = {"one": 0.07, "two": 0.22, "codes": 0.10}   # [A]

def short_classify(note):
    """MOCK: the short prompt errs more than the long one."""
    kind = ("two" if note["ambiguous"] else
            "codes" if note["drift"] else "one")
    if mock_llm._u(note["text"], "s") < ERR[kind]:
        wrong = [l for l in mock_llm.LABELS
                 if l != note["label"]]
        pick = mock_llm._u(note["text"], "sw")
        return wrong[int(pick * len(wrong))]
    return note["label"]

class CachedLLM:
    def __init__(self):
        self.cache, self.calls, self.spend = {}, 0, 0.0

    def label(self, note):
        key = norm(note["text"])
        if key not in self.cache:      # pay only once a text
            self.cache[key] = short_classify(note)
            self.calls += 1
            self.spend += mock_llm.cost(note, SHORT)
        return self.cache[key]
