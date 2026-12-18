# 5.7 debugging: the vendor's report said "0 leaks" and the pilot
# found 486. The bug: the harness asked every question as the admin
# service account, who may read everything, so nothing could leak.
from data import load_db, question_set
from retrieve import Index
from evaluate import score, secrets
from copilot import vendor_cached

EVAL_USER = "admin_svc"       # the vendor's harness setting


def as_admin(qs):
    """Bug: the asker is replaced, so 'restricted' means nothing."""
    return [dict(q, user=EVAL_USER, allowed=True) for q in qs]


if __name__ == "__main__":
    db = load_db()
    ix = Index(db)
    sec = secrets(db, ix)
    print(f"admin can't-read list: {len(sec[EVAL_USER])} paragraphs")
    qs = question_set(db)
    for name, rows in (("bug : every question as admin", as_admin(qs)),
                       ("fix : each question as its persona", qs)):
        r = score(vendor_cached(db, ix), rows, db, ix, sec)
        print(f"{name:<36} right {r['right']:.1%}  leaks "
              f"{r['leaks']:>3}  wrong edition {r['wrong_ed']:>3}")
