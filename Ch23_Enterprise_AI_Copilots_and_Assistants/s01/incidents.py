# Step 5.6: the four pilot incidents, replayed through the Q5
# copilot and the production copilot.
from data import load_db
from retrieve import Index
from copilot import copilot
from prod import prod


def ask(run, user, q, **ctx):
    a = run(dict(q=q, user=user, **ctx))
    return a["text"] + (f" [Note: {a['note']}]" if "note" in a else "")


if __name__ == "__main__":
    db = load_db()
    # I1: an SIU memo is saved in the claims folder by mistake and
    # moved to the SIU folder an hour later.
    db.execute("INSERT INTO docs VALUES ('SIU-MEMO', 'SIU memo', "
               "'siu_note', 'SIU-MEMO', '2026-01-01', NULL, 'SIU', "
               "'2026-11-01')")
    db.execute("INSERT INTO paras VALUES ('SIU-MEMO§1', 'SIU-MEMO', "
               "'Watch list. Claims from the Brook Lane repair shop "
               "are on the SIU watch list this month.')")
    db.execute("INSERT INTO acl VALUES ('SIU-MEMO', 'claims')")
    ix = Index(db)
    q5, pr = copilot(db, ix), prod(db, ix)
    q = "Is the Brook Lane repair shop on a watch list?"
    d = dict(as_of="2026-11-02")
    print("I1  09:00 a motor handler asks; the memo is open to claims")
    for name, run in (("Q5  ", q5), ("prod", pr)):
        print(f"    {name}: {ask(run, 'motor_handler', q, **d)}")
    db.execute("UPDATE acl SET grp = 'siu' WHERE doc = 'SIU-MEMO'")
    print("    10:00 the memo moves to SIU; another motor handler asks")
    for name, run in (("Q5  ", q5), ("prod", pr)):
        print(f"    {name}: {ask(run, 'motor_handler', q, **d)}")
    print("I2  asked from the claim screen, claim CLM-55120 (policy "
          "from 2025)")
    q = "What is the escape of water excess on Home Plus?"
    print(f"    Q5  : {ask(q5, 'home_handler', q, claim='CLM-55120')}")
    print(f"    prod: {ask(pr, 'home_handler', q, claim='CLM-55120')}")
    print(f"    prod, no claim open: {ask(pr, 'home_handler', q)}")
    print("I3  a runbook last reviewed in August 2025")
    q = "The payment file was rejected, what do I do?"
    for name, run in (("Q5  ", q5), ("prod", pr)):
        print(f"    {name}: {ask(run, 'motor_handler', q, **d)}")
    print("I4  handler words")
    for q in ("new starter shadowing period",
              "outage, how to log a first notice of loss"):
        for name, run in (("Q5  ", q5), ("prod", pr)):
            print(f"    {name}: {ask(run, 'home_handler', q, **d)}")
    from data import question_set
    from copilot import pilot_log
    from evaluate import score, secrets, show
    db = load_db()
    ix = Index(db)
    sec = secrets(db, ix)
    show("Production copilot, eval set",
         score(prod(db, ix), question_set(db), db, ix, sec))
    show("Production copilot, pilot fortnight replayed",
         score(prod(db, ix), pilot_log(db), db, ix, sec))
