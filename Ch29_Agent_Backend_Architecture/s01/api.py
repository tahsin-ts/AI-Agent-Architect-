# Q2: the run API. Each function is one HTTP endpoint and returns
# (status code, JSON body). The work itself happens in a worker.
import hashlib
import json
from data import Q

REQUIRED = {"invoice": str, "supplier": str, "amount": float,
            "po": str}


def body_hash(raw):
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def check(body):
    """Return an error message, or None if the body is valid."""
    for f, t in REQUIRED.items():
        v = body.get(f)
        if v is None or (t is float and not isinstance(
                v, (int, float))) or (t is str and not v):
            return f"field '{f}' missing or wrong type"
    return None if body["amount"] > 0 else "amount must be > 0"


def create_run(db, tenant, key, raw, now, hash_fn=body_hash):
    """POST /runs  (header Idempotency-Key: key)"""
    if not key:
        return 400, {"error": "Idempotency-Key header required"}
    body = json.loads(raw)
    err = check(body)
    if err:
        return 422, {"error": err}
    n = db.execute("SELECT COUNT(*) FROM runs").fetchone()[0] + 1
    run_id, h = f"run_{n:06d}", hash_fn(raw)
    db.execute("BEGIN IMMEDIATE")
    took = db.execute(Q["q_claim"], dict(
        tenant=tenant, key=key, hash=h, run_id=run_id, now=now))
    if took.rowcount == 1:                 # first time: a new run
        db.execute("INSERT INTO runs (id, tenant, kind, status, "
                   "input, created, updated) VALUES (?, ?, "
                   "'invoice', 'queued', ?, ?, ?)",
                   (run_id, tenant, raw, now, now))
        db.execute("COMMIT")
        return 201, {"run_id": run_id, "status": "queued",
                     "version": 1}
    db.execute("COMMIT")
    held = db.execute(Q["q_key"], dict(tenant=tenant, key=key)
                      ).fetchone()
    if held["body_hash"] != h:             # same key, other body
        return 409, {"error": "key already used with another body"}
    code, run = get_run(db, tenant, held["run_id"])
    return 200, run                        # a retry: same run back


def get_run(db, tenant, run_id):
    """GET /runs/{id}"""
    r = db.execute(Q["q_run"], dict(run_id=run_id, tenant=tenant)
                   ).fetchone()
    if r is None:                          # not yours: not found
        return 404, {"error": "no such run"}
    steps = [s[0] for s in db.execute(
        "SELECT action FROM steps WHERE run_id = ? ORDER BY n",
        (run_id,))]
    return 200, {"run_id": r["id"], "status": r["status"],
                 "version": r["version"], "wait_for": r["wait_for"],
                 "steps": steps}


def resume(db, tenant, run_id, version, decision, by, now):
    """POST /runs/{id}/resume  {version, decision, by}"""
    if decision not in ("approve", "reject"):
        return 422, {"error": "decision must be approve or reject"}
    db.execute("BEGIN IMMEDIATE")
    moved = db.execute(Q["q_resume"], dict(
        run_id=run_id, tenant=tenant, version=version, now=now))
    if moved.rowcount == 1:
        n = db.execute("SELECT COUNT(*) FROM steps WHERE run_id=?",
                       (run_id,)).fetchone()[0] + 1
        db.execute("INSERT INTO steps VALUES (?, ?, 'approve', ?, ?)",
                   (run_id, n, json.dumps(dict(decision=decision,
                    by=by, version=version)), now))
        db.execute("COMMIT")
        return 200, {"run_id": run_id, "status": "queued"}
    db.execute("COMMIT")
    code, run = get_run(db, tenant, run_id)
    if code == 404:
        return 404, run
    if run["status"] != "waiting":
        return 409, {"error": f"run is {run['status']}, not waiting"}
    return 409, {"error": "stale version", "version": run["version"]}


if __name__ == "__main__":
    from data import open_db, raw
    db = open_db()
    b = raw(dict(invoice="T07-INV-00412", supplier="Dunmore IT",
                 amount=7350.0, po="PO-44120"))
    print("1 POST  key=inv-412     ", create_run(db, "t07", "inv-412",
                                                 b, 1.0))
    print("2 retry same key, body  ", create_run(db, "t07", "inv-412",
                                                 b, 31.0))
    print("3 same key, new amount  ", create_run(
        db, "t07", "inv-412", b.replace("7350", "7530"), 40.0))
    print("4 same key, other acct  ", create_run(db, "t11", "inv-412",
                                                 b, 41.0))
    print("5 no key                ", create_run(db, "t07", "", b,
                                                 42.0))
    print("6 GET from other acct   ", get_run(db, "t11", "run_000001"))
    db.execute("UPDATE runs SET status='waiting', version=2 "
               "WHERE id='run_000001'")
    print("7 resume v2             ", resume(db, "t07", "run_000001",
                                             2, "approve", "mo", 50.0))
    print("8 resume again (2nd tap)", resume(db, "t07", "run_000001",
                                             2, "approve", "mo", 50.4))
