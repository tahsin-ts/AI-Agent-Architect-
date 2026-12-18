# Step 4: the vendor plan scored three ways. The vendor's own test
# (every question asked once, as the admin service account), the
# per-persona eval set, and the replayed pilot fortnight.
from data import load_db, question_set, QUESTIONS
from retrieve import Index, post_filter
from answer import vendor
from evaluate import score, secrets, show
from copilot import vendor_cached, pilot_log


def vendor_plain(db, ix):
    def run(q):
        seen, cite = post_filter(ix, db, q["user"], q["q"])
        return vendor(q["q"], seen, cite, ix.text)
    return run


if __name__ == "__main__":
    db = load_db()
    ix = Index(db)
    sec = secrets(db, ix)
    qs = question_set(db)
    demo = [dict(q, user="admin_svc", allowed=True) for q in qs
            if q["user"] == "siu_investigator"
            and q["as_of"] == "2026-09-14"
            and not q["key"].startswith(("HR", "RI"))]
    show("Vendor test (admin account)", score(vendor_plain(db, ix),
                                              demo, db, ix, sec))
    show("Eval set (each persona, both dates)",
         score(vendor_cached(db, ix), qs, db, ix, sec))
    log = pilot_log(db)
    show("Pilot fortnight replayed",
         score(vendor_cached(db, ix), log, db, ix, sec))
