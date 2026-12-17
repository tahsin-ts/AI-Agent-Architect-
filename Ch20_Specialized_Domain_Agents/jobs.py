# Q5b · Job queue in SQLite: lease, checkpoint, publish once.
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
  filing_id TEXT, version INT, state TEXT DEFAULT 'queued',
  owner TEXT, lease_until REAL, tries INT DEFAULT 0, error TEXT,
  PRIMARY KEY(filing_id, version));
CREATE TABLE IF NOT EXISTS done_sentences(
  filing_id TEXT, version INT, n INT, text TEXT,
  PRIMARY KEY(filing_id, version, n));
CREATE TABLE IF NOT EXISTS published(
  filing_id TEXT, version INT, body TEXT, at REAL,
  PRIMARY KEY(filing_id, version));
CREATE TABLE IF NOT EXISTS log(
  at REAL, filing_id TEXT, worker TEXT, event TEXT);
"""
MAX_TRIES = 3

def open_db(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=5)
    db.executescript(SCHEMA)
    return db

def enqueue(db, filing_id, version):
    db.execute("INSERT OR IGNORE INTO jobs(filing_id, version) "
               "VALUES(?, ?)", (filing_id, version))

def claim(db, worker, now, lease_s=120):
    """Take one job no one holds, or whose lease ran out."""
    row = db.execute(
        "UPDATE jobs SET state='running', owner=?, lease_until=?,"
        " tries=tries+1 WHERE rowid=(SELECT rowid FROM jobs"
        " WHERE state IN ('queued','running') AND"
        " (lease_until IS NULL OR lease_until<?)"
        " ORDER BY rowid LIMIT 1)"
        " RETURNING filing_id, version, tries",
        (worker, now + lease_s, now)).fetchone()
    if row and row[2] > MAX_TRIES:
        db.execute("UPDATE jobs SET state='dead', error='too many"
                   " tries' WHERE filing_id=? AND version=?",
                   row[:2])
        return claim(db, worker, now, lease_s)
    return row

def still_mine(db, job, worker):
    """Fencing: a late worker must not write after losing its lease."""
    fid, ver, tries = job
    return db.execute("SELECT 1 FROM jobs WHERE filing_id=? AND "
                      "version=? AND owner=? AND tries=? AND "
                      "state='running'", (fid, ver, worker, tries)
                      ).fetchone() is not None

def save_sentence(db, job, worker, n, text):
    if not still_mine(db, job, worker):
        raise RuntimeError("lease lost")
    db.execute("INSERT OR IGNORE INTO done_sentences VALUES(?,?,?,?)",
               (job[0], job[1], n, text))

def done_so_far(db, job):
    return dict(db.execute("SELECT n, text FROM done_sentences "
                           "WHERE filing_id=? AND version=?",
                           job[:2]).fetchall())

def publish(db, job, worker, body, now):
    """Publish once per (filing, version); a repeat does nothing."""
    if not still_mine(db, job, worker):
        raise RuntimeError("lease lost")
    db.execute("BEGIN IMMEDIATE")              # both rows or neither
    cur = db.execute("INSERT OR IGNORE INTO published VALUES(?,?,?,?)",
                     (job[0], job[1], body, now))
    db.execute("UPDATE jobs SET state='done' WHERE filing_id=? AND "
               "version=?", job[:2])
    db.execute("COMMIT")
    return cur.rowcount == 1

def fail(db, job, error, fatal=False, now=0.0, delay=60.0):
    """Fatal: dead. Provider trouble: back later, the try refunded."""
    if fatal:
        db.execute("UPDATE jobs SET state='dead', error=?, owner=NULL"
                   " WHERE filing_id=? AND version=?",
                   (error, *job[:2]))
        return "dead"
    db.execute("UPDATE jobs SET state='queued', error=?, owner=NULL,"
               " tries=tries-1, lease_until=? WHERE filing_id=? AND"
               " version=?", (error, now + delay, *job[:2]))
    return "requeued"

def hold(db, job, why):
    db.execute("UPDATE jobs SET state='held', error=?, owner=NULL "
               "WHERE filing_id=? AND version=?", (why, *job[:2]))
    return "held"

def log(db, now, job, worker, event):
    db.execute("INSERT INTO log VALUES(?,?,?,?)",
               (now, job[0] if job else None, worker, event))
