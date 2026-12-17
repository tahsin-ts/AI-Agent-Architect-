"""Scenario 01 worked numbers: what letting a model pick the next step
costs, what in-memory state costs the customs team, and the five teams'
load. Inputs are assumptions for the interview [A]; results are derived
[D] or simulated [S]. Model calls are counted, not made.
Run: python3 calc_frameworks.py
"""
import random

PRICE = 0.012               # $ per model call, average [A]
TASKS = 6                   # newsletter tasks [A]
SEL_ERR = 0.10              # selector picks a wrong speaker [A]
PILOT_LOST, PILOT_RUNS = 11, 140   # customs pilot [A, from the team]
TEAMS = [  # team, runs a month, model calls a run now, after, framework
    ("Customs", 1200, 7, 7, "CrewAI -> LangGraph"),
    ("Help desk", 30000, 4.6, 4.6, "LangGraph -> prebuilt agent"),
    ("Analytics", 2000, 5.0, 5.0, "AutoGen, kept, turn cap 10"),
    ("Marketing", 4, 13, 6, "CrewAI hierarchical -> sequential"),
    ("Finance ops", 15000, 2.0, 2.0, "LangChain -> Semantic Kernel"),
]


def pattern(kind, err=SEL_ERR, runs=20000, seed=1):
    """Model calls and share of runs that follow the plan."""
    if kind == "sequential":
        return TASKS, 1.0
    if kind == "hierarchical":
        return TASKS + 1 + TASKS, 1.0      # plan + do + review each
    rnd, calls, clean = random.Random(seed), 0, 0
    for _ in range(runs):                   # selector group chat
        done, c, wrong = 0, 0, False
        while done < TASKS and c < 60:
            c += 2                          # selector + speaker
            if rnd.random() < err: wrong = True   # a wasted turn
            else: done += 1
        calls += c; clean += not wrong
    return calls / runs, clean / runs


def main():
    print("1. One 6-task job, three ways to pick the next step [D] [S]")
    print(f"   {'pattern':<14}{'model calls':>12}{'follow the plan':>17}"
          f"{'$ a run':>9}")
    for k in ("sequential", "hierarchical", "selector"):
        c, ok = pattern(k)
        print(f"   {k:<14}{c:>12.1f}{ok:>16.0%}{c * PRICE:>9.3f}")

    print("\n2. The five teams, a month [D]")
    print(f"   {'team':<12}{'runs':>8}{'calls now':>11}{'calls after':>13}"
          f"{'$ now':>9}{'$ after':>9}  change")
    for t, runs, now, after, fw in TEAMS:
        print(f"   {t:<12}{runs:>8,}{now:>11}{after:>13}"
              f"{runs * now * PRICE:>9,.0f}{runs * after * PRICE:>9,.0f}"
              f"  {fw}")
    lost = PILOT_LOST / PILOT_RUNS
    print(f"   customs runs lost in a wait, pilot: {PILOT_LOST}/{PILOT_RUNS}"
          f" = {lost:.1%}; at 1,200 a month: {1200 * lost:.0f} lost "
          f"[D]; with a database checkpointer: 0")

    print("\n3. Scaling [D]")
    print(f"   {'x':<4}{'customs runs':>13}{'lost (memory)':>15}"
          f"{'selector calls':>16}{'sequential calls':>18}")
    for x in (1, 3, 10):
        r = 1200 * x
        sc, _ = pattern("selector")
        print(f"   {x:<4}{r:>13,}{r * lost:>15,.0f}"
              f"{4 * x * sc:>16,.0f}{4 * x * TASKS:>18,}")

    print("\n4. Sensitivity [S]")
    print(f"   {'selector error':<16}{'calls':>7}{'follow the plan':>17}")
    for e in (0.0, 0.05, 0.10, 0.20, 0.30):
        c, ok = pattern("selector", e)
        print(f"   {e:<16.0%}{c:>7.1f}{ok:>16.0%}")
    print(f"   {'restarts a month':<18}{'customs lost a month':>22}")
    base = lost / 4                         # pilot had ~4 restarts [A]
    for n in (1, 4, 8, 30):
        p = 1 - (1 - base) ** n
        print(f"   {n:<18}{1200 * p:>22.0f}")


if __name__ == "__main__":
    main()
