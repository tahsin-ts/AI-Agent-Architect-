# Q2: the eval set and the baseline, from the help desk's own data.
# The demo used 50 clean emails; this samples the inbox as it is.
import json, sqlite3
from data import load_db, demo_fifty

Q = open(__file__.replace("evalset.py", "queries.sql")).read()
q1, q2, q3 = [s.split("\n", 1)[1] for s in Q.split("-- q")[1:]]


def kappa(a, b):
    """Cohen's kappa: agreement beyond what chance would give."""
    n = len(a); labels = set(a) | set(b)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(k) / n) * (b.count(k) / n) for k in labels)
    return (po - pe) / (1 - pe)


def build(db):
    ids = [r[0] for r in db.execute(q2)]
    rows = db.execute(
        f"SELECT id, body, intent, code, multi, fwd, attach, lang,"
        f" safety FROM emails WHERE id IN ({','.join('?' * len(ids))})",
        ids).fetchall()
    keys = "id body intent code multi fwd attach lang safety".split()
    return [dict(zip(keys, r)) for r in rows]


def slices(db, ids):
    return db.execute(q3, (json.dumps(ids),)).fetchone()


if __name__ == "__main__":
    db = load_db()
    print("== baseline per intent (per week)")
    total = 0
    for intent, n, m, h in db.execute(q1):
        total += h
        print(f"  {intent:<16}{n:>5} emails {m:>5} min  {h:>4.0f} h")
    print(f"  {'all':<16}{'':>5}        {'':>5}      {total:>4.0f} h")
    ev = build(db)
    all_ids = [r[0] for r in db.execute("SELECT id FROM emails")]
    print(f"== eval set: {len(ev)} emails,",
          f"{sum(r['safety'] for r in ev)} safety")
    print("  hard-case share  multi chain attach other-lang")
    print("  inbox          ", slices(db, all_ids))
    print("  eval set       ", slices(db, [r["id"] for r in ev]))
    print("  demo 50        ", (0.0, 0.0, 0.0, 0.0))
    k = kappa([r["code"] for r in ev], [r["intent"] for r in ev])
    agree = sum(r["code"] == r["intent"] for r in ev) / len(ev)
    print(f"== disposition code vs two reviewers: agree {agree:.1%},",
          f"kappa {k:.2f}")
