# Production ingestion: leased jobs, page checkpoints, a cache
# for OCR and captions, guarded calls, quarantine for text that
# gives orders, and a publish that is all-or-nothing.
import hashlib, json, re
from guards import Retryable, Fatal, Open, Breaker, Bucket, retry
from ingest import chunk_page
from store import connect

LEASE, MAX_TRIES = 60.0, 3
ORDERS = re.compile(r"ignore (all |previous )+instructions|"
                    r"system prompt|you are now|tell technicians",
                    re.I)
JOBS = """CREATE TABLE IF NOT EXISTS jobs (
  doc TEXT, rev TEXT, state TEXT, tries INT DEFAULT 0,
  owner TEXT, lease_until REAL, error TEXT, PRIMARY KEY (doc, rev));
CREATE TABLE IF NOT EXISTS done_pages (doc TEXT, rev TEXT,
  page INT, els TEXT, PRIMARY KEY (doc, rev, page));
CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, val TEXT);
CREATE TABLE IF NOT EXISTS quarantine (doc TEXT, page INT,
  text TEXT, reason TEXT);"""

def key(kind, obj):                   # same content, same key
    raw = json.dumps(obj, sort_keys=True).encode()
    return kind + ":" + hashlib.sha256(raw).hexdigest()[:16]

class Worker:
    def __init__(self, name, db, clock, ocr, vlm):
        self.name, self.db, self.clock = name, db, clock
        self.ocr, self.vlm = ocr, vlm        # the real services
        self.vlm_breaker = Breaker(clock, fails=3, cool=30.0)
        self.ocr_rate = Bucket(clock, rate=5, size=5)
        self.calls = {"ocr": 0, "vlm": 0, "cache": 0}
        self.events = []                     # retry log lines
        db.executescript(JOBS)

    def claim(self):
        """Take one queued job, or one whose lease has run out."""
        now = self.clock.now()
        with self.db:
            row = self.db.execute(
                "SELECT doc, rev FROM jobs WHERE state='queued' OR "
                "(state='running' AND lease_until < ?) LIMIT 1",
                (now,)).fetchone()
            if row:
                self.db.execute(
                    "UPDATE jobs SET state='running', owner=?, "
                    "lease_until=?, tries=tries+1 WHERE doc=? AND "
                    "rev=?", (self.name, now + LEASE, *row))
        return row

    def cached(self, kind, obj, fn):
        k = key(kind, obj)
        hit = self.db.execute("SELECT val FROM cache WHERE key=?",
                              (k,)).fetchone()
        if hit:
            self.calls["cache"] += 1
            return json.loads(hit[0])
        val = fn()
        self.db.execute("INSERT INTO cache VALUES (?,?)",
                        (k, json.dumps(val)))
        return val

    def perceive(self, page):
        """Elements of one page; OCR and captions guarded, cached."""
        els = page["elements"]
        if page["scanned"]:
            def do_ocr():
                self.ocr_rate.take()
                self.calls["ocr"] += 1
                out, log = retry(lambda: self.ocr(page), self.clock)
                self.events += log
                return out
            els = self.cached("ocr", page, do_ocr)
        out = []
        for el in els:
            if el["kind"] == "figure":
                def do_vlm(el=el):
                    self.calls["vlm"] += 1
                    return self.vlm_breaker.call(lambda: retry(
                        lambda: self.vlm(el), self.clock)[0])
                el = dict(el, caption=self.cached("vlm", el, do_vlm))
            out.append(el)
        return out

    def run(self, docs, crash_after=None):
        job = self.claim()
        if not job:
            return None
        doc = docs[job]
        try:
            for i, page in enumerate(doc["pages"]):
                if self.db.execute(
                        "SELECT 1 FROM done_pages WHERE doc=? AND "
                        "rev=? AND page=?", (*job, page["page"])
                        ).fetchone():
                    continue                  # checkpoint: skip
                if crash_after is not None and i >= crash_after:
                    return "killed"           # deploy kills worker
                els = self.perceive(page)
                with self.db:
                    self.db.execute(
                        "INSERT INTO done_pages VALUES (?,?,?,?)",
                        (*job, page["page"], json.dumps(els)))
            self.publish(doc, job)
            return "published"
        except (Retryable, Open, Fatal) as e:
            return self.fail(job, e)

    def fail(self, job, e):
        tries = self.db.execute("SELECT tries FROM jobs WHERE doc=? "
                                "AND rev=?", job).fetchone()[0]
        dead = isinstance(e, Fatal) or tries >= MAX_TRIES
        with self.db:
            self.db.execute(
                "UPDATE jobs SET state=?, owner=NULL, error=? "
                "WHERE doc=? AND rev=?",
                ("dead" if dead else "queued", str(e), *job))
        return ("dead letter: " if dead else "retry later: ") + str(e)

    def publish(self, doc, job):
        """Stage every chunk, then swap revisions in one commit."""
        owner = None if doc["tenant"] == "*" else doc["tenant"]
        db = self.db
        with db:
            db.execute("INSERT OR IGNORE INTO documents VALUES "
                       "(?,?,?)", (doc["id"], doc["model"], owner))
            db.execute("INSERT INTO revisions VALUES "
                       "(?,?,'staging',?,?)", (*job,
                       len(doc["pages"]), str(self.clock.now())))
            for page in doc["pages"]:
                els = json.loads(db.execute(
                    "SELECT els FROM done_pages WHERE doc=? AND "
                    "rev=? AND page=?", (*job, page["page"])
                    ).fetchone()[0])
                src = "ocr" if page["scanned"] else "pdf"
                for c in chunk_page(doc, page, els, src):
                    if ORDERS.search(c.text):      # data, not orders
                        db.execute("INSERT INTO quarantine VALUES "
                                   "(?,?,?,?)", (c.doc, c.page,
                                   c.text, "text gives orders"))
                        continue
                    elem = c.id.rsplit(".", 1)[1].split("-", 1)[1]
                    db.execute("INSERT INTO chunks VALUES "
                               "(?,?,?,?,?,?,?,?)", (c.id, c.doc,
                               c.rev, elem, c.page, c.modality,
                               c.source, c.text))
            db.execute("UPDATE revisions SET state='retired' WHERE "
                       "doc=? AND state='active'", (doc["id"],))
            db.execute("UPDATE revisions SET state='active' WHERE "
                       "doc=? AND rev=?", job)
            if owner:
                db.execute("INSERT OR IGNORE INTO doc_access VALUES "
                           "(?,?)", (doc["id"], owner))
            db.execute("UPDATE jobs SET state='done', owner=NULL "
                       "WHERE doc=? AND rev=?", job)

def enqueue(db, doc):
    db.executescript(JOBS)
    with db:
        db.execute("INSERT INTO jobs (doc, rev, state) VALUES "
                   "(?,?,'queued')", (doc["id"], doc["rev"]))
