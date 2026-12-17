"""SIMULATED audit of 300 past briefs: analysts checked every claim.
For each claim: its kind, how many documents stated it, how many
independent origins those documents came from, and whether it was
right. Accuracy by origin count is ASSUMED (P_RIGHT)."""
import random, sqlite3, os

HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(19)
db = sqlite3.connect(os.path.join(HERE, "audit.db"))
db.executescript("""
DROP TABLE IF EXISTS audit;
CREATE TABLE audit (
  brief_id  INTEGER NOT NULL,
  claim_id  INTEGER PRIMARY KEY,
  kind      TEXT NOT NULL CHECK (kind IN ('number','name','event')),
  n_docs    INTEGER NOT NULL CHECK (n_docs >= 1),
  n_origins INTEGER NOT NULL CHECK (n_origins BETWEEN 1 AND n_docs),
  correct   INTEGER NOT NULL CHECK (correct IN (0, 1)));""")
P_RIGHT = {1: 0.70, 2: 0.92, 3: 0.97, 4: 0.97}     # [A] by origins
KIND_W = {"number": 0.55, "name": 0.25, "event": 0.20}
rows, cid = [], 0
for brief in range(1, 301):
    for _ in range(random.randint(4, 8)):
        cid += 1
        kind = random.choices(list(KIND_W), list(KIND_W.values()))[0]
        k = random.choices([1, 2, 3, 4], [0.42, 0.28, 0.18, 0.12])[0]
        burst = 0.5 if kind == "event" else 0.7     # events copy more
        copies = sum(min(int(random.expovariate(burst)), 6)
                     for _ in range(k))
        rows.append((brief, cid, kind, k + copies, k,
                     int(random.random() < P_RIGHT[k])))
db.executemany("INSERT INTO audit VALUES (?,?,?,?,?,?)", rows)
db.commit()
print(f"{len(rows)} claims in 300 briefs")
