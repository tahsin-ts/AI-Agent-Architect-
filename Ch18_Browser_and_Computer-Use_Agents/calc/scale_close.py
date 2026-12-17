# Scenario 03 scaling: the chosen plan (file import + UIA for exceptions) and the accountant's review time
# at 1x, 3x and 10x the payments. Same tier shares as calc_close.py; times are assumptions [A].
import random
from calc_close import matcher, PAYMENTS
import calc_close

REVIEW_PROPOSAL_S = 20      # [A] accountant checks one proposed posting in the batch view
WORK_UNMATCHED_S = 180      # [A] accountant works one line that matches nothing
VISION_S, UIA_S, FILE_S = 4.0, 0.25, 300   # [A] same as calc_close.py

def run(x):
    calc_close.PAYMENTS = PAYMENTS * x
    t = matcher(random.Random(7))
    calc_close.PAYMENTS = PAYMENTS
    exc = t["to a person"] + t["amount + customer"]
    uia = 4 * exc // 3 + 40
    agent_min = (uia * UIA_S + 12 * VISION_S + FILE_S) / 60
    review_h = (t["amount + customer"] * REVIEW_PROPOSAL_S + t["to a person"] * WORK_UNMATCHED_S) / 3600
    return PAYMENTS * x, exc, uia, agent_min, review_h, t["to a person"]

if __name__ == "__main__":
    print(f"{'scale':<6}{'payments':>9}{'exceptions':>11}{'UIA calls':>10}{'agent min':>10}"
          f"{'unmatched':>10}{'review h':>9}")
    for x in (1, 3, 10):
        n, exc, uia, m, h, um = run(x)
        print(f"{str(x) + 'x':<6}{n:>9}{exc:>11}{uia:>10}{m:>10.1f}{um:>10}{h:>9.1f}")
    print("today (assumed): 3 accountants x 4 days = 96 h a month; pilot agent 20.0 h of clicking")
