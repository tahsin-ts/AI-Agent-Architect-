"""Scenario 02, 4.5 debugging exercise: two weeks after the fix (rules
C) shipped, 6% of trip plans end at the revision limit and are flagged
for review. Seeded replay of 2,000 requests with mock agents. Corporate
travellers need refundable fares; the fare search tool cannot filter
by refundability, so the critic keeps sending flights back.
Run: python3 debug_refundable.py
"""
import random

CORP = 0.12               # corporate requests [A]
NONREF = 0.80             # cheapest fare is non-refundable [A]
MAX_REV = 2


def fare_search(rnd, refundable_filter, need_ref):
    if refundable_filter and need_ref:
        return {"fare": 588, "refundable": True}
    ref = rnd.random() > NONREF
    return {"fare": 412 if not ref else 530, "refundable": ref}


def plan(rnd, tool_fixed, log=None):
    need_ref = rnd.random() < CORP
    revisions, turns = 0, 3                   # planner, flights, hotels
    while True:
        f = fare_search(rnd, tool_fixed, need_ref)
        turns += 1                            # critic
        ok = f["refundable"] or not need_ref
        if log is not None:
            log.append(f"critic verdict={'accept' if ok else 'revise'} "
                       f"target=flights fare={f['fare']} "
                       f"refundable={f['refundable']} revisions={revisions}")
        if ok: return "accepted", turns, need_ref
        if revisions == MAX_REV: return "revision limit", turns, need_ref
        revisions += 1; turns += 1            # flights searches again


def replay(tool_fixed, n=2000, seed=6):
    rnd, out, corp_lim = random.Random(seed), {}, 0
    sample = []
    for i in range(n):
        log = []
        end, turns, corp = plan(rnd, tool_fixed, log)
        out[end] = out.get(end, 0) + 1
        corp_lim += end == "revision limit" and corp
        if end == "revision limit" and not sample:
            sample = [f"TR-{6000 + i}"] + log
    return out, corp_lim, sample


if __name__ == "__main__":
    for fixed in (False, True):
        out, corp_lim, sample = replay(fixed)
        print("fare tool with refundable filter, constraint passed"
              if fixed else "rules C as shipped, fare tool unchanged")
        for k, v in out.items():
            print(f"   {k:<16}{v:>6} ({v / 2000:.1%})")
        print(f"   corporate among revision-limit runs: {corp_lim}")
        if sample and not fixed:
            print(f"   trace {sample[0]}:")
            for line in sample[1:]: print("     " + line)
        print()
