# 5.8 alternative: one search index per access group, instead of
# one shared index with a pre-filter. Nobody can rank a paragraph
# from a group they are not in, because it is not in their index.
import time
from data import load_db, question_set
from retrieve import Index, allowed_docs
from answer import grounded
from evaluate import score, secrets


class Rows:
    """Lets Index read a subset of paragraphs instead of the db."""
    def __init__(self, rows):
        self.rows = rows

    def execute(self, _sql):
        return self.rows


def build_one(db, grp):
    rows = [dict(r) for r in db.execute(
        "SELECT p.id, p.doc, p.text FROM paras p JOIN acl a "
        "ON a.doc = p.doc WHERE a.grp = ?", (grp,))]
    return Index(Rows(rows))


def group_indexes(db):
    return {g: build_one(db, g) for (g,) in
            db.execute("SELECT DISTINCT grp FROM acl").fetchall()}


def per_group(db, gix):
    def run(q):
        grps = [r[0] for r in db.execute(
            "SELECT grp FROM members WHERE user = ?", (q["user"],))]
        ok = allowed_docs(db, q["user"], q["as_of"])  # editions
        hits, text = [], {}
        for g in grps:                       # search each, merge
            for pid, s in gix[g].scored(q["q"], 5, allowed=ok):
                hits.append((s, pid))        # idf is per index, so
                text[pid] = gix[g].text[pid]  # scores don't compare
        top = [pid for _, pid in sorted(hits, key=lambda h:
                                        (-h[0], h[1]))[:5]]
        return grounded(q["q"], top, text)
    return run


if __name__ == "__main__":
    db = load_db()
    t0 = time.perf_counter()
    ix = Index(db)
    t_one = time.perf_counter() - t0
    t0 = time.perf_counter()
    gix = group_indexes(db)
    t_grp = time.perf_counter() - t0
    copies = sum(i.N for i in gix.values())   # shared doc: k copies
    print(f"one index  : {ix.N} paragraphs stored, built in "
          f"{t_one*1000:.0f} ms [M]")
    print(f"per group  : {len(gix)} indexes, {copies} paragraphs "
          f"stored, built in {t_grp*1000:.0f} ms [M]")
    t0 = time.perf_counter()
    for g in ("claims", "siu"):         # a memo moves claims -> siu
        gix[g] = build_one(db, g)
    print(f"memo moved claims -> siu: two indexes rebuilt in "
          f"{(time.perf_counter()-t0)*1000:.0f} ms [M]; the shared "
          f"index needs none (SQL decides)")
    sec = secrets(db, ix)
    r = score(per_group(db, gix), question_set(db), db, ix, sec)
    print(f"per group, eval set: right {r['right']:.1%}  leaks "
          f"{r['leaks']}  wrong edition {r['wrong_ed']}  cited "
          f"{r['cited']:.1%}")
