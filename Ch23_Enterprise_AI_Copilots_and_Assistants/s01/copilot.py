# Q5: the rebuilt copilot. Pre-filtered retrieval for the policy
# date, grounded answers, and a cache whose key includes WHAT the
# asker may read, so one person's answer is never served to
# someone who could not have seen its sources.
import hashlib
import random
import re
from data import QUESTIONS, USERS, gold_para
from retrieve import Index, allowed_docs, post_filter
from answer import grounded, vendor


def norm(q):
    return " ".join(re.findall(r"[a-z0-9£]+", q.lower()))


def fingerprint(doc_ids):
    """Same readable set (same groups, same editions) -> same key."""
    return hashlib.sha256("\n".join(sorted(doc_ids)).encode()
                          ).hexdigest()[:16]


def vendor_cached(db, ix, cache=None):
    """The vendor plan, with its cache keyed on the text alone."""
    cache = {} if cache is None else cache

    def run(q):
        key = norm(q["q"])
        if key not in cache:
            seen, cite = post_filter(ix, db, q["user"], q["q"])
            cache[key] = vendor(q["q"], seen, cite, ix.text)
        return cache[key]
    return run


def copilot(db, ix, cache=None, stats=None):
    cache = {} if cache is None else cache
    stats = {"hit": 0, "miss": 0} if stats is None else stats
    memo = {}

    def run(q):
        q = dict(q, as_of=q.get("as_of") or TODAY)   # no date: today
        who = (q["user"], q["as_of"])
        if who not in memo:                    # one SQL call per
            ok = allowed_docs(db, *who)        # user and date
            memo[who] = (ok, fingerprint(ok))
        ok, fp = memo[who]
        key = (norm(q["q"]), fp)
        if key in cache:
            stats["hit"] += 1
            return cache[key]
        stats["miss"] += 1
        hits = ix.search(q["q"], 5, allowed=ok)
        cache[key] = grounded(q["q"], hits, ix.text)
        return cache[key]
    return run


TODAY = "2026-11-20"
PILOT = [("motor_handler", 18), ("home_handler", 18),
         ("team_leader", 3), ("siu_investigator", 1)]


def pilot_log(db, days=10, per_user=11, seed=7):
    """Two pilot weeks: 40 handlers asking about real claims, whose
    policies started on many dates (36% before the 2026 edition)."""
    rng = random.Random(seed)
    acl = {}
    for r in db.execute("SELECT a.doc, a.grp FROM acl a"):
        acl.setdefault(r[0], set()).add(r[1])
    users = [u for u, n in PILOT for _ in range(n)]
    probes = [k for k in QUESTIONS if k[0].startswith(
        ("SIU", "HR", "RI"))]
    normal = [k for k in QUESTIONS if k not in probes]
    log = []
    for day in range(days):
        for user in users:
            for _ in range(per_user):
                is_siu = user == "siu_investigator"
                pool = probes if (is_siu or rng.random() < 0.06) \
                    else normal
                key, variants = rng.choice(pool)
                d = (f"2025-{rng.randint(4, 12):02d}-15"
                     if rng.random() < 0.36 else
                     f"2026-{rng.randint(1, 11):02d}-15")
                gold = gold_para(db, key, d)
                log.append(dict(q=rng.choice(variants), user=user,
                                as_of=d, gold=gold, key=key, day=day,
                                allowed=bool(acl[gold.split("§")[0]]
                                             & set(USERS[user]))))
    rng.shuffle(log)
    log.sort(key=lambda r: r["day"])
    return log


if __name__ == "__main__":
    from data import load_db, question_set
    from evaluate import score, secrets, show
    db = load_db()
    ix = Index(db)
    sec = secrets(db, ix)
    st = {"hit": 0, "miss": 0}
    show("Rebuilt copilot, eval set",
         score(copilot(db, ix), question_set(db), db, ix, sec))
    show("Rebuilt copilot, pilot fortnight replayed",
         score(copilot(db, ix, stats=st), pilot_log(db), db, ix,
               sec))
    print(f"  cache hits {st['hit']} of {st['hit'] + st['miss']} "
          f"({st['hit'] / (st['hit'] + st['miss']):.0%})")
