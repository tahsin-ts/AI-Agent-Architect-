# Checks on the worked numbers for Scenarios 03 to 06.
import random
import s03_calc as s3
import s04_calc as s4
import s05_calc as s5
import s06_calc as s6

n = bad = 0


def check(name, ok):
    global n, bad
    n += 1
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}")


p = s3.peak()
check("S03 batching sends fewer messages than one per token",
      p["batch_msgs"] < p["tok_msgs"])
check("S03 spreading reconnects over 30 s cuts the storm 30x",
      s3.storm(3000, 1) == 30 * s3.storm(3000, 30))
w, q = s3.buffered()
check("S03 a buffered event waits longer during a tool call", q > w)
check("S03 at least two gateway nodes at every scale",
      all(r[2] >= 2 for r in s3.scale()))
check("S04 a leaked admin account exposes every account in 3 products",
      s4.blast()[0][1] == 1400 * 3)
check("S04 a run token exposes one account", s4.blast()[3][1] == 1)
busy = s4.slots_busy({"Payroll": 30.0})
check("S04 a slow Payroll tool overfills the shared pool",
      sum(busy.values()) > s4.SHARED)
check("S04 with bulkheads only Payroll is over its slots",
      [p for p in s4.PRODUCTS if busy[p] > s4.CAPS[p]] == ["Payroll"])
check("S04 a shorter permission cache shortens the worst case",
      s4.revoked(0.25)[0] < s4.revoked(24)[0])
evs = s5.events(random.Random(29))
a = s5.as_built(evs, random.Random(29))
check("S05 the handler as built posts some changes twice",
      a["posted_twice"] > 0)
b = s5.inbox(evs, random.Random(29), "event_id")
c = s5.inbox(evs, random.Random(29), "natural")
check("S05 dedupe on event id still posts some twice",
      b["posted_twice"] > 0)
check("S05 dedupe on (record, version) posts nothing twice",
      c["posted_twice"] == 0)
check("S05 the replay is the same every run",
      s5.as_built(evs, random.Random(29)) == a)
check("S06 rewriting the whole session grows with turns squared",
      s6.rewrite_kb(40, 1) > 3.9 * s6.rewrite_kb(20, 1))
db, obj = s6.design_gb(140)
check("S06 the redesign keeps less than a third of today's growth",
      db + obj < 140 / 3)
t, wrong, runs = s6.ties(random.Random(29))
check("S06 sorting by time restores some runs in the wrong order",
      0 < wrong <= t)
print(f"\n{n - bad}/{n} checks pass")
