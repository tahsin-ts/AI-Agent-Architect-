# Support (not a listing): simulated audit log of 600 old free-text drafts, every number checked
# by an analyst. Writes fin.db. Labels and rates are simulated for this scenario.
import random, sqlite3
from sim import make_filing, PLAN, OLD_RATES, truth, mistake, fmt

rng = random.Random(7)
db = sqlite3.connect("fin.db")
db.executescript("DROP TABLE IF EXISTS claims; CREATE TABLE claims (draft_id INT, claim_no INT, "
                 "metric TEXT, kind TEXT, error TEXT);")   # error NULL = the analyst found it right
for d in range(600):
    facts = make_filing(rng)
    for k in range(rng.randint(4, 14)):                  # old drafts held 4 to 14 numbers
        tpl, slot = rng.choice(PLAN)
        v, kind = truth(slot, facts)
        err = next((e for e, p in OLD_RATES.items() if rng.random() < p), None)
        shown = mistake(v, kind, err, rng) if err else v
        bad = err if fmt(shown, kind) != fmt(v, kind) else None
        db.execute("INSERT INTO claims VALUES (?,?,?,?,?)", (d, k, slot[1], kind, bad))
db.commit()
n, w = db.execute("SELECT COUNT(*), COUNT(error) FROM claims").fetchone()
print(f"{n} numbers in 600 drafts; {w} marked wrong by analysts")
