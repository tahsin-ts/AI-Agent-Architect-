# 5.7: the tests say a retry returns the same run; the payments log
# shows two runs for one key. Replay both requests step by step.
from data import Q, open_db, raw

B = raw(dict(invoice="T19-INV-02231", supplier="Corran Foods",
             amount=1840.0, po="PO-63310"))


def check_then_insert(db, tenant, key, run_id, log):
    """The first draft: look for the key, insert if it is missing.
    A generator, so two requests can take turns between lines."""
    held = db.execute("SELECT run_id FROM idem_keys WHERE tenant=? "
                      "AND key=?", (tenant, key)).fetchone()
    log.append(f"{run_id}: SELECT key -> {held and held[0]}")
    yield
    if held is None:
        db.execute("INSERT INTO runs (id, tenant, kind, status, "
                   "input, created, updated) VALUES (?, ?, 'invoice'"
                   ", 'queued', ?, 0, 0)", (run_id, tenant, B))
        db.execute("INSERT OR REPLACE INTO idem_keys VALUES "
                   "(?, ?, 'h', ?, 0)", (tenant, key, run_id))
        log.append(f"{run_id}: INSERT run and key")
    yield


def claim_first(db, tenant, key, run_id, log):
    """Q2: take the key first; only the winner creates a run."""
    took = db.execute(Q["q_claim"], dict(tenant=tenant, key=key,
                      hash="h", run_id=run_id, now=0)).rowcount
    log.append(f"{run_id}: INSERT key ON CONFLICT -> rows {took}")
    yield
    if took == 1:
        db.execute("INSERT INTO runs (id, tenant, kind, status, "
                   "input, created, updated) VALUES (?, ?, 'invoice'"
                   ", 'queued', ?, 0, 0)", (run_id, tenant, B))
        log.append(f"{run_id}: INSERT run")
    yield


def replay(fn, interleave):
    db, log = open_db(), []
    a = fn(db, "t19", "inv-2231", "run_A", log)
    b = fn(db, "t19", "inv-2231", "run_B", log)
    order = [a, b, a, b] if interleave else [a, a, b, b]
    for g in order:
        next(g, None)
    runs = db.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
    return runs, log


if __name__ == "__main__":
    for fn in (check_then_insert, claim_first):
        for inter in (False, True):
            runs, log = replay(fn, inter)
            how = "interleaved" if inter else "one after another"
            print(f"{fn.__name__:17} {how:17} runs created: {runs}")
            for line in log:
                print("    " + line)
