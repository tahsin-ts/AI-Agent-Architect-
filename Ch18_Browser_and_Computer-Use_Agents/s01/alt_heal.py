# 5.7 alternative: keep the recorded flow, heal selectors.
# Each step keeps a fingerprint from the day it was recorded;
# on a new page the best-scoring element of the same tag wins.
from minibrowser import Browser
from pages import page

W = {"text": 3, "name": 2, "id": 2, "role": 2, "nth": 1}

def fingerprint(n):
    sib = [s for s in n.parent.kids if s.tag == n.tag]
    return {"tag": n.tag, "text": n.label(), "id": n.a.get("id"),
            "name": n.a.get("name"), "role": n.a.get("role"),
            "nth": sib.index(n) + 1}

def heal(b, fp, min_score=1):
    """Most similar element now on the page, or None."""
    best, top = None, 0
    for n in b.root.walk():
        if n.tag != fp["tag"] or not n.parent:
            continue
        now = fingerprint(n)
        s = sum(w for k, w in W.items()
                if fp[k] and now[k] == fp[k])
        if s > top:
            best, top = n, s
    return best if top >= min_score else None

def record(version="v1"):
    """Fingerprints of the four steps on the recorded page."""
    b = Browser(page(version))
    ins = [n for n in b.root.walk() if n.tag == "input"]
    btn = next(n for n in b.root.walk() if n.tag == "button")
    st = b.find_id("conf")
    return [("type", fingerprint(i), i.a["name"]) for i in ins] + \
           [("click", fingerprint(btn), None),
            ("read", fingerprint(st), None)]
