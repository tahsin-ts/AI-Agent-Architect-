"""Scenario 03 worked numbers: weighted scores for CrewAI, LangGraph and a
custom orchestrator, cost of each, which weights flip the answer, and
what in-memory state costs as volume grows. Weights and scores are the
architect's assumptions [A]; results are derived [D].
Run: python3 calc_selection.py
"""
from itertools import product

W = {"control": .25, "debug": .20, "durable": .15, "lockin": .15,
     "time": .15, "team": .10}
S = {"A. CrewAI":    {"control": 2, "debug": 3, "durable": 2,
                      "lockin": 3, "time": 5, "team": 4},
     "B. LangGraph": {"control": 5, "debug": 4, "durable": 5,
                      "lockin": 3, "time": 4, "team": 3},
     "C. Custom":    {"control": 5, "debug": 4, "durable": 2,
                      "lockin": 5, "time": 2, "team": 3}}
WEEKS = {"A. CrewAI": 2 + 4, "B. LangGraph": 4, "C. Custom": 9}
UPKEEP = {"A. CrewAI": 2, "B. LangGraph": 2, "C. Custom": 10}  # wk/yr
EXIT = {"A. CrewAI": 8, "B. LangGraph": 2, "C. Custom": 0}     # weeks
ENG_WEEK = 4000             # $ loaded cost of an engineer-week [A]
RUNS, LOST = 1200, 11 / 140  # runs a month; pilot loss in memory [A]
RERUN = 0.5                  # engineer-hours to redo a lost run [A]


def score(w, opt):
    return sum(w[k] * S[opt][k] for k in w)


def main():
    print("1. Weighted score out of 5 [D]")
    for o in S:
        parts = " + ".join(f"{W[k]:.2f}x{S[o][k]}" for k in W)
        print(f"   {o:<13} {parts} = {score(W, o):.2f}")

    print("\n2. Cost over two years, engineer-weeks [D]")
    print(f"   {'option':<13}{'to ship':>8}{'upkeep 2y':>10}{'exit':>6}"
          f"{'total':>7}{'$':>10}")
    for o in S:
        t = WEEKS[o] + 2 * UPKEEP[o] + EXIT[o]
        print(f"   {o:<13}{WEEKS[o]:>8}{2 * UPKEEP[o]:>10}{EXIT[o]:>6}"
              f"{t:>7}{t * ENG_WEEK:>10,}")

    print("\n3. Runs lost in a wait if state stays in memory [D]")
    print(f"   {'x':<4}{'runs a month':>13}{'lost':>7}{'hours to redo':>15}")
    for x in (1, 3, 10):
        r = RUNS * x
        print(f"   {x:<4}{r:>13,}{r * LOST:>7.0f}{r * LOST * RERUN:>15.0f}")

    print("\n4. Sensitivity: which weights flip the answer [D]")
    flips = []
    for lock, time_ in product((.15, .20, .25, .30), (.15, .10, .05, 0)):
        w = dict(W, lockin=lock, time=time_)
        rest = 1 - lock - time_
        base = W["control"] + W["debug"] + W["durable"] + W["team"]
        for k in ("control", "debug", "durable", "team"):
            w[k] = W[k] * rest / base
        b, c = score(w, "B. LangGraph"), score(w, "C. Custom")
        flips.append((lock, time_, b, c))
    print(f"   {'lock-in':>8}{'time':>6}{'B':>6}{'C':>6}  winner")
    for lock, t, b, c in flips:
        print(f"   {lock:>8.0%}{t:>6.0%}{b:>6.2f}{c:>6.2f}  "
              f"{'C' if c > b else 'B'}")
    print("   durability score of C if it uses a database checkpointer "
          "library (2 -> 4):")
    S["C. Custom"]["durable"] = 4
    print(f"   C = {score(W, 'C. Custom'):.2f} against B "
          f"{score(W, 'B. LangGraph'):.2f}")


if __name__ == "__main__":
    main()
