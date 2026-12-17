# MOCK model API and warehouse faults for the production code. No language model runs: the
# "model" returns the scripted SQL for each question and attempt (questions.py), and can be told
# to fail first with transient errors (timeouts, 429, 503) so the guards have something to do.
from guards import Transient
from questions import EVAL

BY_TEXT = {q: cands for q, _, cands in EVAL.values()}

class ModelAPI:
    def __init__(self, faults=()):
        self.faults, self.calls, self.errors = list(faults), 0, 0
    def generate(self, question, feedback, attempt):
        self.calls += 1
        if self.faults:
            f = self.faults.pop(0)
            if f:
                self.errors += 1
                raise Transient(f)
        cands = BY_TEXT[question]
        return cands[min(attempt, len(cands)) - 1]

class FlakyRun:
    """Wraps a run function; fails the first n calls as a busy warehouse would."""
    def __init__(self, run, fail_first=0, msg="503 warehouse busy"):
        self.run, self.left, self.msg, self.calls = run, fail_first, msg, 0
    def __call__(self, db, sql):
        self.calls += 1
        if self.left > 0:
            self.left -= 1
            raise Transient(self.msg)
        return self.run(db, sql)

class FakeClock:
    def __init__(self, t=0.0): self.t = t
    def now(self): return self.t
    def sleep(self, s): self.t += s
