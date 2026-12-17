# Q5b. The labelling worker in production: one label per note
# even when a carrier sends it twice, a cache by normalised
# text, guarded LLM calls, a strict answer check, a fallback
# that is labelled as one, and a replay when the LLM is back.
import re
from collections import Counter
from guards import retry, Breaker, Bucket, Transient, Fatal
from guards import BreakerOpen
from cascade import multi_clause
from notes import LABELS
import mock_llm

ONE = re.compile(r"\b(" + "|".join(LABELS) + r")\b", re.I)
ORDERS = re.compile(r"ignore (all |previous )?instructions"
                    r"|\blabel (it |this )?as\b", re.I)
REF = re.compile(r"\b(ref|#)\s*\d+", re.I)

def norm(text):
    """Cache key: lower case, single spaces, no ref numbers."""
    return " ".join(REF.sub(r"\1 n", text.lower()).split())

def parse(raw):
    """Exactly one of the six labels in the answer, else None."""
    found = {m.upper() for m in ONE.findall(raw or "")}
    return found.pop() if len(found) == 1 else None

class Labeler:
    def __init__(self, db, nb, llm, clock, rng,
                 ver="nb-1103+p7", threshold=0.95, rate=2.0):
        self.db, self.nb, self.llm = db, nb, llm
        self.clock, self.rng = clock, rng
        self.ver, self.th = ver, threshold
        self.breaker = Breaker(clock, fails=3, cool=30.0)
        self.bucket = Bucket(clock, rate, size=10)
        self.cache, self.log = {}, []
        self.stats = Counter()

    def save(self, n, label, route, source, conf, cost=0.0):
        """Insert once: the primary key drops a duplicate."""
        self.db.execute("INSERT OR IGNORE INTO notes VALUES"
                        " (?,?,?,?)", (n["id"], n["carrier"],
                                       n["received"], n["text"]))
        cur = self.db.execute(
            "INSERT OR IGNORE INTO labels VALUES (?,?,?,?,?,?,?)",
            (n["id"], self.ver, label, route, source,
             round(conf, 4), cost))
        self.db.commit()
        self.stats[source if cur.rowcount else "duplicate"] += 1
        return source if cur.rowcount else "duplicate"

    def label(self, n):
        if self.db.execute(
                "SELECT 1 FROM labels WHERE note_id=? AND"
                " model_ver=?", (n["id"], self.ver)).fetchone():
            self.stats["duplicate"] += 1
            return "duplicate"                  # no second call
        lab, conf = self.nb.predict(n["text"])
        if ORDERS.search(n["text"]):            # text gives orders
            return self.save(n, lab, "review", "nb", conf)
        if conf >= self.th and not multi_clause(n["text"]):
            return self.save(n, lab, "nb", "nb", conf)
        key = norm(n["text"])
        if key in self.cache:                   # paid for already
            self.stats["cache_hit"] += 1
            return self.save(n, self.cache[key], "llm", "llm", conf)
        if not self.bucket.take():
            self.stats["deferred"] += 1
            return "deferred"                   # caller requeues
        try:
            got = self.ask(n)
        except (BreakerOpen, Transient, Fatal) as e:
            self.log.append(f"t={self.clock.now():5.2f}s "
                            f"{n['id']} fallback: {e}")
            return self.save(n, lab, "llm", "nb_fallback", conf)
        if got is None:                         # never readable
            return self.save(n, lab, "llm", "nb_fallback", conf)
        self.cache[key] = got
        return self.save(n, got, "llm", "llm", conf,
                         mock_llm.cost(n))

    def ask(self, n):
        """One call, and one repair call if the answer does not
        hold exactly one label."""
        for attempt in (1, 2):
            raw = self.breaker.call(lambda: retry(
                lambda: self.llm(n, attempt), self.clock,
                self.rng, deadline=20.0, log=self.log))
            self.stats["llm_calls"] += 1
            got = parse(raw)
            if got:
                return got
            self.log.append(f"{n['id']} unreadable: {raw!r}")
        return None

    def replay(self, notes):
        """Ask again for notes that got a fallback label."""
        rows = self.db.execute(
            "SELECT note_id FROM labels WHERE source="
            "'nb_fallback' AND model_ver=?", (self.ver,))
        todo = {r[0] for r in rows}
        done = 0
        for n in notes:
            if n["id"] not in todo:
                continue
            got = self.ask(n)
            if got:
                self.db.execute(
                    "UPDATE labels SET label=?, source='llm',"
                    " cost_usd=? WHERE note_id=? AND model_ver=?",
                    (got, mock_llm.cost(n), n["id"], self.ver))
                done += 1
        self.db.commit()
        return done
