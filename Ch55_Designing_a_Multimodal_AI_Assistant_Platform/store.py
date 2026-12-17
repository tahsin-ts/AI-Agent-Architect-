# Q4 driver: load manuals into SQLite, log every question and
# answer, publish a new revision, then run the saved queries.
import re, sqlite3, time
from corpus import DOCS, AH200_B, NORTHGATE
from ingest import Store, chunk_page, load
from questions import QUESTIONS
import rag

NOW = "2026-12-14T09:00:00Z"

def queries(path="queries.sql"):
    out = {}
    for part in open(path).read().split("-- name: ")[1:]:
        name, body = part.split("\n", 1)
        out[name.strip()] = body
    return out

def connect():
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(open("schema.sql").read())
    db.executemany("INSERT INTO tenants VALUES (?,?)",
                   [("aurora", "Aurora field service"),
                    ("northgate", "Northgate Estates")])
    return db

def publish(db, doc):
    """Stage every chunk, then retire old and activate new at once."""
    owner = None if doc["tenant"] == "*" else doc["tenant"]
    db.execute("INSERT OR IGNORE INTO documents VALUES (?,?,?)",
               (doc["id"], doc["model"], owner))
    with db:                               # one transaction
        db.execute("INSERT INTO revisions VALUES (?,?,'staging',?,?)",
                   (doc["id"], doc["rev"], len(doc["pages"]), NOW))
        for page, els, src in load(doc):
            for c in chunk_page(doc, page, els, src):
                elem = c.id.rsplit(".", 1)[1].split("-", 1)[1]
                db.execute("INSERT INTO chunks VALUES "
                           "(?,?,?,?,?,?,?,?)", (c.id, c.doc, c.rev,
                           elem, c.page, c.modality, c.source, c.text))
        db.execute("UPDATE revisions SET state='retired' WHERE doc=? "
                   "AND state='active'", (doc["id"],))
        db.execute("UPDATE revisions SET state='active' WHERE doc=? "
                   "AND rev=?", (doc["id"], doc["rev"]))
    if owner:
        db.execute("INSERT INTO doc_access VALUES (?,?)",
                   (doc["id"], owner))

def log(db, qid, q, r, channel, tenant="aurora"):
    db.execute("INSERT INTO questions VALUES (?,?,?,?,?,?)",
               (qid, tenant, r.get("unit") or rag.unit_from(
                   q.get("text", ""), q.get("photo"),
                   q.get("voice"))[0], channel,
                q.get("text") or q.get("voice"), NOW))
    for i, c in enumerate(r.get("hits", []), 1):
        db.execute("INSERT INTO retrievals VALUES (?,?,?)",
                   (qid, i, c.id))
    db.execute("INSERT INTO answers VALUES (?,?,?,?,?,?,?,?)",
               (qid, r["status"], r.get("answer"), r.get("cite"),
                r.get("why"), "reader-mock", "rag-v2.3",
                r.get("ms", 0.0)))

def channel_of(q):
    return ("phone" if q.get("voice") else
            "app photo" if q.get("photo") else "web chat")

if __name__ == "__main__":
    db, mem = connect(), Store()
    for d in DOCS + [NORTHGATE]:
        publish(db, d); mem.ingest(d)
    cap = {"id": "Q12", "text": "fan motor capacitor for the AH-200",
           "pattern": QUESTIONS[9]["pattern"],
           "shape": QUESTIONS[9]["shape"]}
    asked = QUESTIONS + [cap]
    for n, q in enumerate(asked, 1):
        t = time.perf_counter()
        r = rag.answer(mem, q)
        r["ms"] = round((time.perf_counter() - t) * 1000, 2)
        log(db, n, q, r, channel_of(q))
    publish(db, AH200_B); mem.ingest(AH200_B)  # bulletin SB-2026-07
    Q = queries()
    for name in ("refusals_by_unit", "answers_now_wrong",
                 "channel_health"):
        cur = db.execute(Q[name])
        print(f"-- {name}")
        print("   " + " | ".join(d[0] for d in cur.description))
        for row in cur.fetchall():
            print("   " + " | ".join(str(x) for x in row))
    for tenant in ("aurora", "northgate"):
        rows = db.execute(Q["chunks_for"],
                          {"unit": "AH-200", "tenant": tenant}).fetchall()
        priv = sum(r[0].startswith("NG-SITE") for r in rows)
        print(f"-- chunks_for AH-200, tenant {tenant}: {len(rows)} "
              f"chunks, {priv} from Northgate site notes")
    try:
        db.execute("UPDATE revisions SET state='active' WHERE "
                   "doc='AH-200-SM' AND rev='A'")
    except sqlite3.IntegrityError as e:
        print(f"-- second active revision refused: {e}")
    print("-- revisions:", db.execute("SELECT doc, rev, state FROM "
          "revisions ORDER BY doc, rev").fetchall())
