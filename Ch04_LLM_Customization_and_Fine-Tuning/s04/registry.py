# Step 5.4 runner: a registry for 40 tenants on base b1, a new base b2 now serving, 12 tenants retrained;
# promotion with an eval gate, a rollback and the trigger that stops a cross-tenant alias.
import os, re, sqlite3, random, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
MB = {4: 21, 8: 42, 16: 84, 32: 168, 64: 336}            # all 7 projections, bf16, 8B model (memory.py)

def queries():
    with open(os.path.join(HERE, "queries.sql")) as fh: t = fh.read()
    return {m.group(1): m.group(2).strip().rstrip(";")
            for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", t, re.S)}

def add(db, tenant, base, rank, score, day):
    sha = hashlib.sha256(f"{tenant}{base}{rank}{score}{day}".encode()).hexdigest()
    return db.execute("INSERT INTO adapters (tenant, base_hash, rank, sha256, size_mb, eval_score, created) "
                      "VALUES (?,?,?,?,?,?,?)", (tenant, base, rank, sha, MB[rank], score, day)).lastrowid

def point(db, tenant, alias, aid, at, actor):
    db.execute("INSERT INTO aliases VALUES (?,?,?) ON CONFLICT (tenant, alias) DO UPDATE SET adapter_id = "
               "excluded.adapter_id", (tenant, alias, aid))
    db.execute("INSERT INTO alias_log VALUES (?,?,?,?,?)", (tenant, alias, aid, at, actor))

def promote(db, tenant, at, margin=0.01):
    """Canary becomes prod only if its eval is no worse than prod's by more than margin, on the current base."""
    q = db.execute(queries()["canary_vs_prod"]).fetchall()
    row = next((r for r in q if r[0] == tenant), None)
    if not row: return "no canary"
    _, canary, prod, _ = row
    cid = db.execute("SELECT adapter_id FROM aliases WHERE tenant=? AND alias='canary'", (tenant,)).fetchone()[0]
    live = db.execute("SELECT current FROM adapters JOIN bases USING (base_hash) WHERE adapter_id=?", (cid,)).fetchone()[0]
    if not live: return "refused: canary is not on the current base"
    if canary < prod - margin: return f"refused: canary {canary:.3f} < prod {prod:.3f}"
    with db:
        point(db, tenant, "prod", cid, at, "promote")
        db.execute("DELETE FROM aliases WHERE tenant=? AND alias='canary'", (tenant,))
    return "promoted"

def rollback(db, tenant, at):
    prev = db.execute(queries()["previous_prod"], {"tenant": tenant}).fetchone()
    if not prev: return "refused: no earlier version on the current base"
    with db: point(db, tenant, "prod", prev[0], at, "rollback")
    return f"prod -> adapter {prev[0]}"

def build():
    db = sqlite3.connect(":memory:"); db.execute("PRAGMA foreign_keys = ON")
    with open(os.path.join(HERE, "schema.sql")) as fh: db.executescript(fh.read())
    db.executemany("INSERT INTO bases VALUES (?,?,?)", [("b1hash", "base-2026-03", 0), ("b2hash", "base-2026-11", 1)])
    rng = random.Random(4)
    for i in range(40):
        t = f"T{i:02d}"
        for v in range(rng.randint(1, 3)):
            aid = add(db, t, "b1hash", rng.choice([8, 16, 16, 32]), round(rng.uniform(0.80, 0.92), 3), f"2026-0{4 + v}-01")
            point(db, t, "prod", aid, f"2026-0{4 + v}-02", "deploy")
    for i in range(12):                                   # retrained on the new base and promoted
        t = f"T{i:02d}"
        point(db, t, "prod", add(db, t, "b2hash", 16, round(rng.uniform(0.86, 0.93), 3), "2026-11-20"),
              "2026-11-21", "deploy")
    for i in range(3):                                    # a second b2 version went live on Dec 1
        t = f"T{i:02d}"
        point(db, t, "prod", add(db, t, "b2hash", 16, round(rng.uniform(0.86, 0.93), 3), "2026-12-01"),
              "2026-12-01", "deploy")
    for i, s in [(12, 0.91), (13, 0.79), (14, 0.88)]:      # three canaries waiting
        point(db, f"T{i:02d}", "canary", add(db, f"T{i:02d}", "b2hash", 16, s, "2026-12-01"), "2026-12-01", "canary")
    db.commit(); return db

if __name__ == "__main__":
    db = build(); q = queries()
    n = lambda s: db.execute(s).fetchone()[0]
    print(f"adapters {n('SELECT COUNT(*) FROM adapters')}, aliases {n('SELECT COUNT(*) FROM aliases')}, "
          f"log rows {n('SELECT COUNT(*) FROM alias_log')}")
    nr = db.execute(q["needs_retrain"]).fetchall()
    print(f"-- needs_retrain: {len(nr)} tenants still on base-2026-03, first: {nr[:3]}")
    print("-- canary_vs_prod (tenant, canary, prod, same_base):")
    for r in db.execute(q["canary_vs_prod"]): print("  ", r)
    for t in ("T12", "T13", "T14"): print(f"-- promote {t}: {promote(db, t, '2026-12-02')}")
    print(f"-- needs_retrain after promotions: {len(db.execute(q['needs_retrain']).fetchall())}")
    print(f"-- rollback T12: {rollback(db, 'T12', '2026-12-03')}")
    print(f"-- rollback T00: {rollback(db, 'T00', '2026-12-03')}")
    print(f"-- rollback T39: {rollback(db, 'T39', '2026-12-03')}")
    print("-- storage_by_base (base, adapters, MB, live):")
    for r in db.execute(q["storage_by_base"]): print("  ", r)
    print("-- unused (count, MB):", db.execute(q["unused"]).fetchone())
    try:
        point(db, "T05", "prod", 1, "2026-12-03", "typo")
    except sqlite3.IntegrityError as e:
        print("-- point T05 at T00's adapter:", e)
