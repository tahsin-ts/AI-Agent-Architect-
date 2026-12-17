# Q5c: the production answer path. A rate limit per user, a cache
# keyed by scope and data version, guarded model and warehouse calls,
# checks in the user's own scope, a badge, and an audit row each time.
import hashlib, os, sqlite3
from agent import badge
from guard import Blocked
from guards import Breaker, Bucket, Clock, retry
from guards import BreakerOpen, RateLimited, Transient
from scope import connect_as, run_scoped
from validate import validate

HERE = os.path.dirname(os.path.abspath(__file__))

class Desk:
    def __init__(self, api, audit_path=":memory:", clock=Clock,
                 run=run_scoped, rng=None, log=print):
        self.api, self.clock, self.run = api, clock, run
        self.rng, self.log, self.cache, self.buckets = rng, log, {}, {}
        self.model_breaker = Breaker("model", clock=clock)
        self.wh_breaker = Breaker("warehouse", clock=clock)
        self.audit = sqlite3.connect(audit_path)
        self.audit.executescript(
            open(os.path.join(HERE, "audit.sql")).read())

    def key(self, user, question, version):
        scope = user["region"] or "ALL"
        q = " ".join(question.lower().split())
        raw = f"{q}|{scope}|{version}".encode()
        return hashlib.sha256(raw).hexdigest()[:8]

    def ask(self, user, question):
        b = self.buckets.setdefault(
            user["id"], Bucket(0.5, 10, self.clock))
        try:
            b.take()
        except RateLimited as e:
            return self.record(user, question, "refused", str(e))
        agent_db, trusted_db, version = connect_as(user)
        k = self.key(user, question, version)
        if k in self.cache:
            self.log(f"{user['id']} cache=HIT key={k}")
            return self.record(user, question, **self.cache[k],
                               hit=True, version=version)
        feedback, tries, calls = None, [], self.api.calls
        for n in range(1, 4):
            gen = lambda: self.model_breaker.call(
                lambda: self.api.generate(question, feedback, n))
            try:
                sql, contract = retry(gen, clock=self.clock,
                                      rng=self.rng)
                cols, rows = retry(lambda: self.wh_breaker.call(
                    lambda: self.run(agent_db, sql)),
                    clock=self.clock, rng=self.rng)
                problems = validate(cols, rows, contract, sql,
                                    trusted_db)
            except Blocked as e:
                problems = [f"blocked: {e}"]
            except (Transient, BreakerOpen) as e:
                self.log(f"{user['id']} unavailable: {e}")
                return self.record(user, question, "error", str(e),
                                   tries, self.api.calls - calls)
            tries.append((n, sql, "; ".join(problems)))
            if not problems:
                res = dict(status="answered", badge=badge(contract),
                           rows=rows, tries=tries)
                self.cache[k] = res
                self.log(f"{user['id']} cache=MISS key={k} "
                         f"rows={len(rows)} badge={res['badge']}")
                return self.record(user, question, **res,
                                   calls=self.api.calls - calls,
                                   version=version)
            feedback = "; ".join(problems)
        return self.record(user, question, "withheld", feedback,
                           tries, self.api.calls - calls)

    def record(self, user, question, status, detail=None, tries=(),
               calls=0, badge=None, rows=None, hit=False,
               version=None):
        with self.audit:
            qid = self.audit.execute(
                "INSERT INTO questions(user_id, scope, question,"
                " status, badge, attempts, model_calls, cache_hit,"
                " data_version, final_sql)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (user["id"], user["region"] or "ALL", question,
                 status, badge, 0 if hit else len(tries), calls,
                 int(hit), version, tries[-1][1] if tries else None)
            ).lastrowid
            self.audit.executemany(
                "INSERT INTO attempts VALUES (?,?,?,?)",
                [(qid, n, s, p) for n, s, p in ([] if hit else tries)])
        return {"status": status, "badge": badge, "rows": rows,
                "detail": detail, "cache_hit": hit}
