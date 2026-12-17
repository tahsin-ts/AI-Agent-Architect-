# Q3a · Find every financial number in a text: value, unit, rounding.
import re
from dataclasses import dataclass
from decimal import Decimal as D

NUM = re.compile(
    r"(?P<sign>-)?(?P<cur>\$)?"
    r"(?P<num>\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s?"
    r"(?P<unit>million|billion|thousand|%|bps)?"
    r"(?:\s?\[(?P<tag>[FM]\d+)\])?")
SCALE = {"thousand": 10**3, "million": 10**6, "billion": 10**9}

@dataclass
class Claim:
    raw: str          # the text as written
    value: D          # dollars, or percent points
    kind: str         # usd or pct
    half_step: D      # what the rounding could hide
    tag: str | None   # citation, F3 or M2, if any

def extract(text):
    out = []
    for m in NUM.finditer(text):
        if not (m["cur"] or m["unit"]):
            continue                 # 2026, Q3, 14 stores: not money
        n = m["num"].replace(",", "")
        places = len(n.split(".")[1]) if "." in n else 0
        if m["unit"] == "%":
            kind, mult = "pct", D(1)
        elif m["unit"] == "bps":
            kind, mult = "pct", D("0.01")
        else:
            kind, mult = "usd", D(SCALE.get(m["unit"], 1))
        half = D(5) * D(10) ** (-places - 1) * mult
        sign = -1 if m["sign"] else 1
        out.append(Claim(m.group(0).strip(), sign * D(n) * mult,
                         kind, half, m["tag"]))
    return out
