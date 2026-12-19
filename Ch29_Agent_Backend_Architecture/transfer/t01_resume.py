"""Lab 01: visa agent API. One application per key; resume by
version."""
import sqlite3, hashlib, json

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE runs (id INTEGER PRIMARY KEY, agency TEXT, status TEXT,
                   version INTEGER DEFAULT 1, body TEXT);
CREATE TABLE keys (agency TEXT, key TEXT, hash TEXT, run INTEGER,
                   PRIMARY KEY (agency, key));
""")

def h(body):                              # same content, same hash
    return hashlib.sha256(json.dumps(body, sort_keys=True)
                          .encode()).hexdigest()[:12]

def create(agency, key, body):
    run = db.execute("INSERT INTO runs (agency, status, body) "
                     "VALUES (?, 'waiting', ?) RETURNING id",
                     (agency, json.dumps(body))).fetchone()[0]
    got = db.execute("INSERT INTO keys VALUES (?, ?, ?, ?) "
                     "ON CONFLICT DO NOTHING", (agency, key, h(body),
                                                run)).rowcount
    if got:
        return 201, run                   # we claimed the key first
    db.execute("DELETE FROM runs WHERE id = ?", (run,))
    old_hash, old_run = db.execute(
        "SELECT hash, run FROM keys WHERE agency = ? AND key = ?",
        (agency, key)).fetchone()
    return (200, old_run) if old_hash == h(body) else (409, None)

def resume(agency, run, version, decision):
    n = db.execute("UPDATE runs SET status = ?, version = version + 1"
                   " WHERE id = ? AND agency = ? AND version = ?"
                   " AND status = 'waiting'",
                   (decision, run, agency, version)).rowcount
    return 200 if n else 409

app = {"passport": "X1234567", "country": "JP", "days": 14}
print("first submit      ", create("ag7", "k-01", app))
print("retry, same body  ", create("ag7", "k-01", app))
print("same key, new body", create("ag7", "k-01", {**app, "days": 30}))
print("approve, version 1", resume("ag7", 1, 1, "approved"))
print("second click, v1  ", resume("ag7", 1, 1, "approved"))
print("other agency      ", resume("ag9", 1, 2, "rejected"))
print("runs stored       ", db.execute("SELECT COUNT(*) FROM runs")
      .fetchone()[0])
