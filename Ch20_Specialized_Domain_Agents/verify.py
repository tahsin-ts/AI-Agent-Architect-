# Q3b · Check every number in a draft against what its citation says.
import re
from dataclasses import dataclass
from decimal import Decimal as D
from claims import extract

@dataclass(frozen=True)
class Cite:
    value: D      # the source value
    kind: str     # usd or pct
    period: str   # Q3_26, YTD_26 ...
    words: str    # what the sentence must call it

PERIOD_WORDS = [("year-to-date", "YTD_26"), ("nine months", "YTD_26"),
                ("third-quarter", "Q3_26"), ("third quarter", "Q3_26"),
                ("the quarter", "Q3_26")]

def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\[])", text)
    return [s.strip() for s in parts if s.strip()]

def phrase_period(s):
    low = s.lower()
    return next((p for w, p in PERIOD_WORDS if w in low), None)

def verify(text, cites, period_of=phrase_period):
    problems = []
    for n, s in enumerate(sentences(text), 1):
        said = period_of(s)
        for c in extract(s):
            ref = cites.get(c.tag)
            if ref is None:
                problems.append((n, "uncited", c.raw))
                continue
            if ref.kind != c.kind:
                problems.append((n, "unit", c.raw))
            elif abs(c.value - ref.value) > c.half_step:
                src = f"{ref.value:,.2f}"
                problems.append((n, "value", f"{c.raw}, source {src}"))
            if c.kind == "usd" and said is None:
                problems.append((n, "no period", c.raw))
            elif said and said != ref.period:
                why = f"{c.raw} is {ref.period}, not {said}"
                problems.append((n, "period", why))
            if not re.search(ref.words, s, re.I):
                problems.append((n, "label",
                                 f"{c.raw} is not '{ref.words}'"))
    return problems
