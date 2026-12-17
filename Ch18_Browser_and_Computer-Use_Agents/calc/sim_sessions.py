# Scenario 04: quote runs on a carrier portal for four customer accounts. Eight browser slots.
# Design A: one shared profile (cookie jar) for all runs - today. Design B: one context per
# account, saved session state, one login at a time per account, identity check before reading.
# Event simulation with a virtual clock; no browser runs. [S] = from this run, [A] = assumed.
import heapq, random

ACCOUNTS = ["Harbor Foods", "Pine Retail", "Coastline Paper", "Mesa Tools"]
RUNS_PER_DAY, SLOTS = 300, 8                 # [A]
SESSION_MIN = 45                             # [A] portal session lifetime
MFA_RATE = 0.4                               # [A] share of logins that ask for MFA
LOCK_AFTER = 4                               # [A] logins in 10 min that lock an account

def day(design, seed=4):
    rng = random.Random(seed)
    starts = sorted(rng.uniform(0, 600) for _ in range(RUNS_PER_DAY))   # minutes, 10-hour day
    jobs = [(t, rng.choice(ACCOUNTS)) for t in starts]
    jar = {"who": None, "until": -1}                     # design A: one jar for everything
    ctx = {a: {"until": -1, "busy_until": -1} for a in ACCOUNTS}  # design B
    logins, mfa, locks, wrong, recent = 0, 0, 0, 0, {a: [] for a in ACCOUNTS}
    free = [0.0] * SLOTS; heapq.heapify(free)
    def login(a, t):
        nonlocal logins, mfa, locks
        logins += 1; mfa += rng.random() < MFA_RATE
        recent[a] = [x for x in recent[a] if t - x < 10] + [t]
        if len(recent[a]) == LOCK_AFTER: locks += 1
    for t, a in jobs:
        start = max(t, heapq.heappop(free)); dur = rng.uniform(1.0, 3.0)
        if design == "A":
            if jar["who"] != a or start > jar["until"]:
                login(a, start); jar.update(who=a, until=start + SESSION_MIN)
            # another run may log the jar in as someone else before this one reads the quote
            read_at = start + dur * 0.8
            others = [(t2, a2) for t2, a2 in jobs if start < t2 < read_at and a2 != a]
            if others:
                wrong += 1; jar.update(who=others[-1][1], until=read_at + SESSION_MIN)
        else:
            c = ctx[a]
            if start > c["until"]:
                start = max(start, c["busy_until"])      # one login at a time per account
                login(a, start); c["until"] = start + SESSION_MIN; c["busy_until"] = start + 0.5
        heapq.heappush(free, start + dur)
    return dict(runs=RUNS_PER_DAY, logins=logins, mfa=mfa, locks=locks, wrong_account_reads=wrong)

if __name__ == "__main__":
    print(f"{'design':<44}{'runs':>5}{'logins':>8}{'MFA':>6}{'locks':>7}{'wrong-account reads':>21}")
    for d, name in (("A", "A today: one shared profile"), ("B", "B context per account + saved state")):
        r = day(d)
        print(f"{name:<44}{r['runs']:>5}{r['logins']:>8}{r['mfa']:>6}{r['locks']:>7}{r['wrong_account_reads']:>21}")
