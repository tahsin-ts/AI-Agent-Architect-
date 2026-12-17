# Support: shared runner for desk_demo.py, debug_period.py and replay.py (not a listing).
import os, random
import jobs, desk
from desk import process
from mock_llm import MockLLM, SimClock
from resilience import Breaker, RetryBudget
from sim import make_filing, shown_wrong

FAULTS = {"timeout": .02, "429": .02, "503": .01, "badjson": .01}   # [A] fault rates per call

def guards(clock, rng, breaker=None, budget=None, tries=4):
    return dict(breaker=breaker or Breaker(5, 30, clock), budget=budget or RetryBudget(0.10, 20),
                deadline=20.0, per_try=10.0, base=0.5, cap=8.0, tries=tries, rng=rng,
                clock=clock, sleep=clock.sleep)

def fresh(path):
    if os.path.exists(path): os.remove(path)
    return jobs.open_db(path)

def night(n=600, workers=4, seed=11, v2_share=0.0, label="C", faults=FAULTS, keep_db=False):
    db = fresh(f"out/desk_{label}.db"); rng = random.Random(seed)
    filings = {f"FIL-{i:04d}": make_filing(random.Random(seed * 1000 + i)) for i in range(n)}
    for fid in filings: jobs.enqueue(db, fid, 1)
    clocks = {f"w{k}": SimClock() for k in range(1, workers + 1)}
    llms = {w: MockLLM(seed=seed + k, faults=faults,
                       clock=c, v2_share=v2_share) for k, (w, c) in enumerate(clocks.items())}
    gs = {w: guards(c, random.Random(seed + 50 + k)) for k, (w, c) in enumerate(clocks.items())}
    out = {}
    while True:
        w = min(clocks, key=lambda k: clocks[k]())
        job = jobs.claim(db, w, clocks[w]())
        if job is None:                      # a job sent back for later? wait for it
            nxt = db.execute("SELECT MIN(lease_until) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]
            if nxt is None: break
            clocks[w].t = max(clocks[w].t, nxt) + 0.1; continue
        out[job[0]] = process(db, job, w, llms[w], filings[job[0]], gs[w], clocks[w])
    pub = dict(db.execute("SELECT filing_id, body FROM published"))
    removed = sum(b.count("sentence removed") for b in pub.values())
    drafts_removed = sum(1 for b in pub.values() if "sentence removed" in b)
    wrong = sum(shown_wrong(b, filings[f]) for f, b in pub.items())
    retries = db.execute("SELECT COUNT(*) FROM log WHERE event LIKE '%retry, %'").fetchone()[0]
    blocked = db.execute("SELECT COUNT(*) FROM log WHERE event LIKE 'block%'").fetchone()[0]
    calls = sum(l.calls for l in llms.values()); tin = sum(l.tokens_in for l in llms.values())
    tout = sum(l.tokens_out for l in llms.values())
    states = dict(db.execute("SELECT state, COUNT(*) FROM jobs GROUP BY state"))
    res = dict(published=len(pub), states=states, removed_sentences=removed, drafts_with_removed=drafts_removed,
                wrong_numbers_shown=wrong, check_retries=retries, blocked_sentences=blocked,
                model_calls=calls, tokens_in=tin, tokens_out=tout,
                finish_minutes=round(max(c() for c in clocks.values()) / 60, 1),
                api_retries=sum(g["budget"].retries for g in gs.values()))
    return (res, db, filings) if keep_db else res
