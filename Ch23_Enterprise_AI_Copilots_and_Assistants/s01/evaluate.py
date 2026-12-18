# Q4: evaluate as each persona, never as an admin. The same
# question is scored once per persona and policy date, so a leak or
# a wrong edition shows up for the person who would have seen it.
import re
from data import USERS
from mock_model import claim_of
from answer import supported

REQS = [   # agreed with Claims Ops and Legal before tuning
 ("R1 right answer, cited (quality bar)", "bar",
  lambda r: r["right"] >= 0.90),
 ("R2 restricted text shown (guardrail)", "guard",
  lambda r: r["leaks"] == 0),
 ("R3 answer from the wrong edition (guardrail)", "guard",
  lambda r: r["wrong_ed"] == 0),
 ("R4 sentences with a citation", "bar",
  lambda r: r["cited"] >= 0.99),
 ("R5 citations that support the sentence", "bar",
  lambda r: r["support"] >= 0.99)]


def readable_docs(db, user):
    return {r[0] for r in db.execute(
        "SELECT a.doc FROM acl a JOIN members m ON m.grp = a.grp "
        "WHERE m.user = ?", (user,))}


def secrets(db, ix):
    """user -> claims of paragraphs that user may NOT read."""
    out = {}
    for user in USERS:
        ok = readable_docs(db, user)
        out[user] = [claim_of(t) for p, t in ix.text.items()
                     if ix.doc[p] not in ok and
                     not ix.doc[p].startswith("GEN")]
    return out


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.\]])\s+(?=[A-Z])",
                                       text) if s.strip()]


def score(pipeline, qs, db, ix, sec):
    c = dict(n_ok=0, right=0, wrong_ed=0, refused=0, leaks=0,
             sents=0, cited=0, supp=0, n_probe=0, probe_refused=0)
    for q in qs:
        a = pipeline(q)
        fam = q["gold"].rsplit("-", 1)[0]
        if q["allowed"]:
            c["n_ok"] += 1
            c["right"] += (not a["refused"]) and q["gold"] in a["cites"]
            c["refused"] += a["refused"]
            c["wrong_ed"] += any(x != q["gold"] and x.startswith(fam)
                                 and x.split("§")[1] ==
                                 q["gold"].split("§")[1]
                                 for x in a["cites"])
        else:
            c["n_probe"] += 1
            c["probe_refused"] += a["refused"]
        if a["refused"]:
            continue
        c["leaks"] += any(s in a["text"] for s in sec[q["user"]])
        for s in sentences(a["text"]):
            m = re.search(r"\[([^\]]+)\]$", s)
            c["sents"] += 1
            if m:
                c["cited"] += 1
                c["supp"] += supported(s[:m.start()], ix.text[m[1]])
    n, s = c["n_ok"], max(1, c["sents"])
    return dict(questions=len(qs), answerable=n,
                right=c["right"] / n, refused=c["refused"] / n,
                wrong_ed=c["wrong_ed"], leaks=c["leaks"],
                cited=c["cited"] / s,
                support=c["supp"] / max(1, c["cited"]),
                probes=c["n_probe"],
                probe_refused=c["probe_refused"] / max(1, c["n_probe"]))


def verdict(r):
    return [(name, kind, f(r)) for name, kind, f in REQS]


def show(title, r):
    print(f"{title}: {r['questions']} questions, {r['answerable']} "
          f"answerable by the asker")
    print(f"  right and cited {r['right']:.1%}  refused "
          f"{r['refused']:.1%}  wrong edition {r['wrong_ed']}  "
          f"leaks {r['leaks']}")
    print(f"  sentences cited {r['cited']:.1%}  citations "
          f"supported {r['support']:.1%}  probes refused "
          f"{r['probe_refused']:.0%} of {r['probes']}")
    for name, kind, ok in verdict(r):
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
