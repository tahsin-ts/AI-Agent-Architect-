"""Scenario 05, 4.5 debugging exercise: after C went live the warranty
team reports duplicate claim reviews. Seeded replay of one month of
2,700 review hand-offs. Release 1 of the support agent's A2A client
waits on a blocking send with a 30-second timeout, and on timeout sends
the request again as a new message, so the warranty agent opens a new
task. Mock warranty agent: 75% decided by rules in 3-40 s, the rest by a
person in minutes to 6 hours.
Run: python3 debug_blocking.py
"""
import math, random

TIMEOUT, RETRIES = 30, 1          # seconds, retries [A, release 1]
HUMAN = 0.25                      # claims a person must review [A]
REVIEWER_MIN = 12                 # reviewer minutes a task [A]


def review_seconds(rnd):
    if rnd.random() > HUMAN:      # decided by rules: 3 to 40 s [A]
        return rnd.uniform(3, 40)
    return min(6 * 3600, math.exp(rnd.gauss(math.log(1800), 1.2)))


class WarrantyAgent:              # mock A2A server
    def __init__(self): self.tasks, self.by_msg = [], {}
    def send(self, case, message_id):
        if message_id in self.by_msg:          # same message: same task
            return self.by_msg[message_id]
        tid = f"task-{len(self.tasks):05d}"
        self.tasks.append((tid, case)); self.by_msg[message_id] = tid
        return tid


def month(fixed, n=2700, seed=9):
    rnd, agent, log = random.Random(seed), WarrantyAgent(), []
    for i in range(n):
        case = f"case-{70000 + i}"
        took = review_seconds(rnd)
        if fixed:                 # return at once with the task id;
            agent.send(case, f"{case}:review")  # retries reuse it
            continue
        for attempt in range(1 + RETRIES):
            tid = agent.send(case, f"{case}:{attempt}")  # new id each
            if took <= TIMEOUT: break
            if len(log) < 3:
                log.append(f"{case} attempt {attempt + 1}: {tid} "
                           f"timed out after {TIMEOUT} s, retrying")
    per_case = {}
    for tid, case in agent.tasks:
        per_case[case] = per_case.get(case, 0) + 1
    dup = sum(c - 1 for c in per_case.values())
    return len(agent.tasks), dup, sum(1 for c in per_case.values()
                                      if c > 1), log


if __name__ == "__main__":
    for fixed in (False, True):
        tasks, dup, cases, log = month(fixed)
        print("fixed: non-blocking send, task id kept, same message id "
              "on retry" if fixed else "release 1: blocking send, 30 s "
              "timeout, new message on retry")
        print(f"   review tasks opened {tasks:,} for 2,700 cases; "
              f"duplicates {dup:,} on {cases:,} cases; reviewer hours "
              f"wasted {dup * REVIEWER_MIN / 60:,.0f}")
        for line in log: print("   " + line)
        print()
