"""Lab 05: marketplace order webhooks for an online shop's agent.
Check the signature, store the event, answer 200 at once; a worker
applies each order's changes in version order, once."""
import sqlite3, hmac, hashlib, json

SECRET = b"shared-with-marketplace"
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE inbox (order_id TEXT, version INTEGER, body TEXT,
                    done INTEGER DEFAULT 0,
                    PRIMARY KEY (order_id, version));
CREATE TABLE orders (id TEXT PRIMARY KEY, version INTEGER,
                     status TEXT);
""")

def sig(raw):
    return hmac.new(SECRET, raw, hashlib.sha256).hexdigest()

def receive(raw, signature):              # the HTTP handler: fast
    if not hmac.compare_digest(signature, sig(raw)):
        return 401
    e = json.loads(raw)
    db.execute("INSERT INTO inbox (order_id, version, body) "
               "VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
               (e["order"], e["version"], raw.decode()))
    return 200                            # duplicate or not: 200

def work():                               # the worker: in order
    rows = db.execute("SELECT order_id, version, body FROM inbox "
                      "WHERE done = 0 ORDER BY order_id, version")
    applied, skipped = [], []
    for oid, ver, body in rows.fetchall():
        cur = db.execute("SELECT version FROM orders WHERE id = ?",
                         (oid,)).fetchone()
        if cur is None or ver > cur[0]:   # never go backwards
            db.execute("INSERT INTO orders VALUES (?, ?, ?) ON CONFLICT"
                       "(id) DO UPDATE SET version = excluded.version,"
                       " status = excluded.status",
                       (oid, ver, json.loads(body)["status"]))
            applied.append(f"{oid} v{ver}")
        else:
            skipped.append(f"{oid} v{ver}")
        db.execute("UPDATE inbox SET done = 1 WHERE order_id = ? AND "
                   "version = ?", (oid, ver))
    return applied, skipped

def send(order, ver, status, new_id=False, forged=False):
    raw = json.dumps({"order": order, "version": ver, "status": status,
                      "event_id": f"{order}-{ver}"
                                  + ("r" if new_id else "")}
                     ).encode()
    return receive(raw, "0" * 64 if forged else sig(raw))

print("v2 arrives first:", send("O-17", 2, "paid"), work())
codes = [send("O-17", 1, "placed"),
         send("O-17", 2, "paid", new_id=True),
         send("O-17", 3, "shipped"),
         send("O-17", 3, "refunded", forged=True)]
print("then v1, v2 again, v3, a forged v3:", codes)
print("applied, skipped:", work())
print("order now:", db.execute("SELECT * FROM orders").fetchall())
print("inbox rows:", db.execute("SELECT COUNT(*) FROM inbox")
      .fetchone()[0])
