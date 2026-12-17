# Support: runs desk.py for real on the MOCK model. Part A shows retries on one filing, Part B a
# worker crash and resume, Part C a 600-filing night with 4 workers, Part D a provider outage.
import os, random, sqlite3
import jobs
from nightlib import guards, fresh, night
from desk import process, REMOVED
from mock_llm import MockLLM, SimClock
from resilience import Breaker, RetryBudget
from sim import make_filing, shown_wrong

print("PART A  one filing, scripted faults: timeout, 429, then a bad JSON reply")
clock = SimClock(); db = fresh("out/desk_a.db"); rng = random.Random(1)
facts = make_filing(random.Random(7))
llm = MockLLM(seed=3, script=["timeout", "429", None, "badjson"], clock=clock)
jobs.enqueue(db, "ACME-10Q", 1); job = jobs.claim(db, "w1", clock())
print("claimed", job)
print("result:", process(db, job, "w1", llm, facts, guards(clock, rng), clock))
for row in db.execute("SELECT round(at,1), event FROM log"): print("  log", row)
print("model calls", llm.calls, " simulated seconds", round(clock(), 1))
print(db.execute("SELECT body FROM published").fetchone()[0])

print("\nPART B  worker w1 crashes after sentence 3; w2 resumes; w1 wakes late")
class Crash(Exception): pass
clock = SimClock(); db = fresh("out/desk_b.db"); rng = random.Random(2)
llm = MockLLM(seed=4, clock=clock); real = llm.pick; seen = []
def crashing(n, timeout):
    if n == 4: raise Crash("w1 process killed")
    seen.append(n); return real(n, timeout)
llm.pick = crashing
jobs.enqueue(db, "ACME-10Q", 1); job1 = jobs.claim(db, "w1", clock(), lease_s=120)
try: process(db, job1, "w1", llm, facts, guards(clock, rng), clock)
except Crash as e: print("w1:", e, "| saved sentences:", sorted(jobs.done_so_far(db, job1)))
print("w2 at t=60 s claims:", jobs.claim(db, "w2", 60.0))
clock.t = 130.0
llm.pick = real; calls0 = llm.calls
job2 = jobs.claim(db, "w2", clock(), lease_s=120); print("w2 at t=130 s claims:", job2)
print("w2 result:", process(db, job2, "w2", llm, facts, guards(clock, rng), clock),
      "| sentence calls made by w2:", llm.calls - calls0 - 1)
try: jobs.save_sentence(db, job1, "w1", 4, "late text")
except RuntimeError as e: print("w1 wakes and writes sentence 4:", e)
print("w2 job state:", db.execute("SELECT state FROM jobs").fetchone()[0])
db.execute("UPDATE jobs SET state='queued', lease_until=NULL")   # operator re-runs the night
job3 = jobs.claim(db, "w3", clock()); calls0 = llm.calls
print("operator re-run, w3 claims", job3, "->",
      process(db, job3, "w3", llm, facts, guards(clock, rng), clock),
      "| sentence calls:", llm.calls - calls0 - 1,
      "| rows in published:", db.execute("SELECT COUNT(*) FROM published").fetchone()[0])

print("\nPART C  earnings night: 600 filings, 4 workers, random faults")
for k, v in night().items(): print(f"  {k:22s} {v}")

print("\nPART D  provider outage: every call gets 503 for 5 minutes")
def outage(protect):
    clock = SimClock(); rng = random.Random(5); db = fresh("out/desk_d.db")
    llm = MockLLM(seed=9, clock=clock); llm.outage = (0, 300)
    br = Breaker(5, 30, clock) if protect else Breaker(10**9, 0, clock)
    bud = RetryBudget(0.10, 20) if protect else RetryBudget(10**9, 10**9)
    filings = {f"FIL-{i:04d}": make_filing(random.Random(i)) for i in range(40)}
    for fid in filings: jobs.enqueue(db, fid, 1)
    during = None
    while True:
        if during is None and clock() >= 300: during = llm.calls
        if not br.allow(): clock.advance(1); continue          # breaker open: wait, call nothing
        job = jobs.claim(db, "w1", clock())
        if job is None:
            if db.execute("SELECT COUNT(*) FROM jobs WHERE state='queued'").fetchone()[0] == 0: break
            clock.advance(5); continue
        process(db, job, "w1", llm, filings[job[0]], guards(clock, rng, br, bud), clock)
    states = dict(db.execute("SELECT state, COUNT(*) FROM jobs GROUP BY state"))
    return during, llm.calls - during, states, round(clock() / 60, 1)
for protect in (False, True):
    d, a, st, m = outage(protect)
    print(f"  {'breaker + budget' if protect else 'plain retries   '}: calls during outage {d:4d}, "
          f"after {a:4d}; jobs {st}; all done at {m} min")
