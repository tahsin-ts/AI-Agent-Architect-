# Step 5.5: the five incidents of the first month, through the first
# runner (Q1-Q3, with keys) and the production runner (Q5).
import json, random
from minigraph import Runner, SqliteSaver
from effects import ERP, Mail, key_for
from prod_runner import ProdRunner, Conflict
import po_agent

APPROVERS = {"lab": ["j.okafor", "r.chen"], "backup": ["finance.ops"]}

def big_order(thread="req-0700", requester="a.silva", extra=None):
    d = {"request": "Order 2 servers for the lab", "team": "lab",
         "requester": requester}
    d.update(extra or {})
    return thread, d

def poison():
    text = {"request": "Order servers asap for the lab", "team": "lab",
            "requester": "a.silva"}
    print("1. POISON REQUEST: no quantity, extract raises every time")
    po_agent.MODEL_CALLS[0] = 0
    run = Runner(po_agent.build(ERP(), Mail(), key_for),
                 SqliteSaver()).run
    tries = 0
    for minute in range(24 * 60):        # queue retries once a minute
        tries += 1
        try: run("req-0701", text); break
        except Exception: continue
    print(f"   first runner: {tries} tries in 24 h, "
          f"{po_agent.MODEL_CALLS[0]} model calls, requester told: no")
    po_agent.MODEL_CALLS[0] = 0
    mail, t = Mail(), [0.0]
    prod = ProdRunner(po_agent.build(ERP(), mail, key_for), mail,
                      APPROVERS, lambda: t[0])
    for minute in range(24 * 60):
        t[0] = minute * 60
        try: status = prod.run("req-0701", text); break
        except Exception: continue
    told = [m for m in mail.outbox if m[0] == "a.silva"]
    print(f"   production:   {minute + 1} tries, "
          f"{po_agent.MODEL_CALLS[0]} model calls, status {status}, "
          f"requester told at minute {minute}: {told[0][1]!r}")

def manager_away(n=40, seed=11):
    print("2. MANAGER AWAY: 15% of approvers answer only after 10 days")
    rnd = random.Random(seed)
    answers = []
    for i in range(n):
        away = rnd.random() < 0.15
        answers.append(240.0 if away else rnd.expovariate(1 / 8))
    backup = [rnd.expovariate(1 / 4) for _ in range(n)]
    simple = sorted(answers)
    mail, t = Mail(), [0.0]
    prod = ProdRunner(po_agent.build(ERP(), mail, key_for), mail,
                      APPROVERS, lambda: t[0] * 3600)
    for i in range(n):
        prod.run(f"r{i}", big_order(f"r{i}")[1])
    done, waits = set(), []
    for hour in range(0, 14 * 24 + 1):
        t[0] = hour
        prod.tick()
        for i in range(n):
            th = f"r{i}"
            if th in done: continue
            st = prod.latest(th)["state"]
            esc = "extra" in st
            if hour >= answers[i] or (esc and hour >= 96 + backup[i]):
                by = "j.okafor" if hour >= answers[i] else "finance.ops"
                prod.decide(th, {"id": f"d{i}", "ok": True, "by": by})
                done.add(th); waits.append(hour)
    p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
    over4 = sum(1 for w in simple if w > 96)
    rem = sum(1 for m in mail.outbox if m[1].startswith("reminder"))
    esc = sum(1 for m in mail.outbox if m[0] == "finance.ops")
    print(f"   first runner: p95 wait {p95(simple):.0f} h, longest "
          f"{max(simple):.0f} h, waiting over 4 days: {over4}")
    print(f"   production:   p95 wait {p95(waits):.0f} h, longest "
          f"{max(waits):.0f} h, reminders {rem}, escalated {esc}")

def conflicting():
    print("3. CONFLICTING ANSWERS: approve on a phone, reject on a "
          "laptop, same second")
    erp, mail = ERP(), Mail()
    saver = SqliteSaver()
    run = Runner(po_agent.build(erp, mail, key_for), saver).run
    th, d = big_order()
    run(th, d)
    stale = saver.latest(th)             # both devices read this
    run(th, resume={"ok": True, "by": "j.okafor"})
    saver.latest = lambda thread, cp=stale: cp
    run(th, resume={"ok": False, "by": "r.chen"})
    rows = saver.db.execute("SELECT step, next, json_extract(state,"
                            " '$.approved') FROM ckpt ORDER BY step")
    hist = [f"{s}:{n}:{'yes' if a else 'no' if a == 0 else '-'}"
            for s, n, a in rows]
    print(f"   first runner: POs {len(erp.pos)}; history "
          f"{' '.join(hist)} (step 3 says rejected, step 4 issued)")
    erp, mail = ERP(), Mail()
    prod = ProdRunner(po_agent.build(erp, mail, key_for), mail,
                      APPROVERS, lambda: 0.0)
    prod.run(th, d)
    stale = prod.latest(th)
    a = prod.decide(th, {"id": "d1", "ok": True, "by": "j.okafor"})
    try:
        b = prod.run(th, resume={"ok": False, "by": "r.chen"},
                     stale=stale)
    except Conflict as e:
        b = f"conflict ({e})"
    late = prod.decide(th, {"id": "d2", "ok": False, "by": "r.chen"})
    print(f"   production:   POs {len(erp.pos)}; phone -> {a}; laptop "
          f"racing -> {b}; laptop after -> {late}")

def self_approval():
    print("4. SELF-APPROVAL: the requester opens a forwarded link")
    erp, mail = ERP(), Mail()
    run = Runner(po_agent.build(erp, mail, key_for), SqliteSaver()).run
    th, d = big_order()
    run(th, d)
    run(th, resume={"ok": True, "by": "a.silva"})
    print(f"   first runner: approved by a.silva, POs {len(erp.pos)}")
    erp, mail = ERP(), Mail()
    prod = ProdRunner(po_agent.build(erp, mail, key_for), mail,
                      APPROVERS, lambda: 0.0)
    prod.run(th, d)
    r1 = prod.decide(th, {"id": "x1", "ok": True, "by": "a.silva"})
    r2 = prod.decide(th, {"id": "x2", "ok": True, "by": "intern7"})
    print(f"   production:   a.silva -> {r1}, intern7 -> {r2}, "
          f"POs {len(erp.pos)}")

def big_state():
    print("5. LARGE STATE: 30% of requests attach a 300 KB quote")
    quote = "Q" * 300_000
    def size(db, table):
        return db.execute(f"SELECT SUM(LENGTH(state)) FROM {table}"
                          ).fetchone()[0]
    saver, mail = SqliteSaver(), Mail()
    run = Runner(po_agent.build(ERP(), mail, key_for), saver).run
    prod = ProdRunner(po_agent.build(ERP(), mail, key_for), mail,
                      APPROVERS, lambda: 0.0)
    for i in range(200):
        d = {"request": "Order 3 monitors", "team": "lab",
             "requester": "a.silva"}
        if i % 10 < 3: d["quote_pdf"] = quote + str(i)
        run(f"q{i}", d); prod.run(f"q{i}", d)
    a, b = size(saver.db, "ckpt"), size(prod.db, "ckpt")
    blobs = sum(len(v) for v in prod.blobs.values())
    print(f"   first runner: checkpoints {a / 1e6:.1f} MB a week")
    print(f"   production:   checkpoints {b / 1e6:.3f} MB + blobs "
          f"{blobs / 1e6:.1f} MB stored once")

if __name__ == "__main__":
    for f in (poison, manager_away, conflicting, self_approval,
              big_state):
        f(); print()
