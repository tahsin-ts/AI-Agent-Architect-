# Q6: the production copilot, changes only. Four pilot incidents:
# I1 a permission changed but a cached answer outlived it; I2 a
# question asked with no policy date got today's wording; I3 an answer
# quoted a runbook nobody had reviewed for over a year; I4 handlers'
# words ("leak", "starter") are not the documents' words.
import re
from datetime import date
from answer import grounded
from copilot import fingerprint, norm
from retrieve import allowed_docs

GLOSSARY = {                         # I4: handler word -> doc words
 "leak": "escape of water", "stolen": "theft", "stay":
 "alternative accommodation", "deadline": "within working day",
 "fast": "within working day", "outage": "claims system outage",
 "down": "claims system outage offline", "starter":
 "new handlers", "shadowing": "shadow handlers"}
CLAIMS = {"CLM-55120": "2025-07-15",   # I2: claims system stand-in
          "CLM-61877": "2026-03-02"}  # claim -> policy start date
ASK_DATE = ("Which claim is this about? Open it in the claims "
            "system, or tell me the policy start date.")
STALE_DAYS = 365                                       # I3


def rewrite(q):
    extra = [v for k, v in GLOSSARY.items()
             if re.search(rf"\b{k}\b", q.lower())]
    return q + (" " + " ".join(extra) if extra else "")


def answer_prod(db, ix, cache, q, today="2026-11-20"):
    as_of = q.get("as_of") or CLAIMS.get(q.get("claim"))    # I2
    if as_of is None:
        return dict(refused=True, text=ASK_DATE, cites=[])
    q = dict(q, as_of=as_of)
    ok = allowed_docs(db, q["user"], as_of)        # I1: live, always
    key = (norm(q["q"]), fingerprint(ok))
    if key in cache:
        return cache[key]
    query = rewrite(q["q"])
    a = grounded(query, ix.search(query, 5, allowed=ok), ix.text)
    for c in a["cites"]:                                # I3
        doc = db.execute("SELECT owner, reviewed FROM docs WHERE "
                         "id = ?", (ix.doc[c],)).fetchone()
        age = (date.fromisoformat(today) -
               date.fromisoformat(doc["reviewed"])).days
        if age > STALE_DAYS:
            a = dict(a, note=f"This page was last reviewed on "
                     f"{doc['reviewed']}; check with {doc['owner']} "
                     f"before acting.")
    cache[key] = a
    return a


def prod(db, ix, cache=None):
    cache = {} if cache is None else cache
    return lambda q: answer_prod(db, ix, cache, q)
