"""Dry run for Step 5.1: the rule-comparison query on 6 claims."""
import sqlite3
rows = [("b1", "c1", "number", 4, 1, 0), ("b1", "c2", "number", 3, 3, 1),
        ("b2", "c3", "name", 6, 2, 1), ("b2", "c4", "event", 5, 1, 0),
        ("b3", "c5", "number", 2, 2, 1), ("b3", "c6", "number", 1, 1, 1)]
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE audit(brief_id, claim_id, kind, n_docs, "
           "n_origins, correct)")
db.executemany("INSERT INTO audit VALUES (?,?,?,?,?,?)", rows)
for r in rows:
    print("  ", r)
q2 = open("audit.sql").read().split(";")[1]
for r in db.execute(q2):
    print("->", r)
