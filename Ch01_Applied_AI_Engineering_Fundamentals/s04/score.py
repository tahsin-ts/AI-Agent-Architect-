# Q1. Turn what a model wrote into values we can compare, then
# score field by field. A raw string compare is the bug.
import re
from decimal import Decimal, InvalidOperation

MON = {m: i for i, m in enumerate("jan feb mar apr may jun "
                                  "jul aug sep oct nov dec".split(), 1)}
SUFFIX = re.compile(r"\s+(ltd|limited|ab|sa|co|inc|gmbh)\.?$", re.I)
FIELDS = ["vendor", "number", "date", "total", "currency"]

def amount(s):
    """'£1,234.56', '(£1,234.56)', '-1.234,56 €' -> Decimal."""
    neg = s.strip().startswith(("-", "("))
    t = re.sub(r"[^\d.,]", "", s)
    if re.search(r",\d{2}$", t):        # European decimal comma
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        v = Decimal(t)
    except InvalidOperation:
        return None
    return -v if neg else v

def date(s):
    """'12 Mar 2026' or '12.03.2026' (day first) -> ISO."""
    m = re.fullmatch(r"(\d{1,2}) (\w{3}) (\d{4})", s.strip())
    if m and m[2].lower() in MON:
        return f"{m[3]}-{MON[m[2].lower()]:02d}-{int(m[1]):02d}"
    m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", s.strip())
    if m:
        return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}"
    return None

def vendor(s):
    return SUFFIX.sub("", s.strip()).lower()

def score(pred, gold, naive=False):
    """Field -> right or not. naive=True compares raw strings,
    as the prototype's notebook did."""
    if naive:
        return {f: str(pred[f]) == str(gold[f]) for f in FIELDS}
    return {"vendor": vendor(pred["vendor"]) == vendor(gold["vendor"]),
            "number": pred["number"].upper() == gold["number"],
            "date": date(pred["date"]) == gold["date"],
            "total": amount(pred["total"]) == gold["total"],
            "currency": pred["currency"].upper() == gold["currency"]}
