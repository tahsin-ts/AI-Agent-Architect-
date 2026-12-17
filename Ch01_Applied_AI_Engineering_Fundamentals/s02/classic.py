# Q1. Two cheap classifiers, standard library only.
# Keyword rules that abstain, and naive Bayes with a confidence.
import math, re
from collections import Counter, defaultdict

RULES = [("CUSTOMS", r"\bcustoms\b|\bhs code\b"),
         ("WEATHER", r"\bsnow\b|\bflooding\b|\bstorm\b"),
         ("REFUSED", r"\brefused\b|\bdeclined\b"),
         ("ADDRESS", r"\bpostcode\b|\baddr\b")]

def rules(text):
    """A label only when exactly one rule fires, else None."""
    t = text.lower()
    hits = {lab for lab, pat in RULES if re.search(pat, t)}
    return hits.pop() if len(hits) == 1 else None

def tokens(text):
    """Words and word pairs: 'torn open' counts as one clue."""
    w = re.findall(r"[a-z0-9]+", text.lower())
    return w + [a + "_" + b for a, b in zip(w, w[1:])]

class NaiveBayes:
    def fit(self, rows):
        if not rows:
            raise ValueError("no training rows")
        self.prior = Counter(r["label"] for r in rows)
        self.n = len(rows)
        self.count = defaultdict(Counter)
        self.total = Counter()
        for r in rows:
            for t in tokens(r["text"]):
                self.count[r["label"]][t] += 1
                self.total[r["label"]] += 1
        self.vocab = {t for c in self.count.values() for t in c}
        return self

    def scores(self, text):
        """Log prior plus log likelihood of each known token."""
        V, out = len(self.vocab), {}
        known = [t for t in tokens(text) if t in self.vocab]
        for lab in self.prior:
            s = math.log(self.prior[lab] / self.n)
            for t in known:
                num = self.count[lab][t] + 1          # add-one
                s += math.log(num / (self.total[lab] + V))
            out[lab] = s
        return out

    def predict(self, text):
        """(label, confidence): the posterior of the best label."""
        sc = self.scores(text)
        top = max(sc.values())
        z = sum(math.exp(v - top) for v in sc.values())
        return max(sc, key=sc.get), 1 / z
