# Scenario 03, Step 8: load, sandbox time, CI time and cost of the redesigned issue-to-PR workflow,
# at 1x, 3x and 10x the issue volume. Per-week stage counts come from the 4-week average of
# sim_issue2pr.py [S]; minutes, CI runs and prices are assumptions for the interview [A].
import sim_issue2pr as sim

STAGE_MIN = {"triage": 1, "plan": 6, "repro": 8, "loop": 25}   # sandbox minutes per issue at each stage [A]
CI_MIN, CI_RUNS = 26, 1.4          # average full-CI minutes (12-40) and full-CI runs per opened PR [A]
NIGHTS, WINDOW_H = 5, 8            # runs happen overnight, five nights a week, 8-hour window [A]
FTE_H = 40                         # hours in an engineer-week, to express reviewer time [A]


def averages():
    rows = sim.weeks()
    n = len(rows)
    t = {k: sum(w[0][k] for w in rows) / n for k in ("opened", "merged", "reverted", "review_min", "cost")}
    r = {k: sum(w[1][k] for w in rows) / n for k in rows[0][1]}
    return t, r


def week(r, x=1):
    issues = 200 * x
    sandbox_min = (issues * STAGE_MIN["triage"] + r["triaged"] * x * STAGE_MIN["plan"]
                   + r["triaged"] * x * STAGE_MIN["repro"] + r["reproduced"] * x * STAGE_MIN["loop"])
    ci_h = r["opened"] * x * CI_RUNS * CI_MIN / 60
    busy_h = sandbox_min / 60 + ci_h
    return dict(issues=issues, prs=r["opened"] * x, kept=(r["merged"] - r["reverted"]) * x,
                reviewer_h=r["review_min"] * x / 60, model=r["cost"] * x, sandbox_h=sandbox_min / 60,
                ci_h=ci_h, slots=busy_h / (NIGHTS * WINDOW_H))


if __name__ == "__main__":
    t, r = averages()
    print("1. One week at today's volume [S] (4-week average from sim_issue2pr.py)")
    print(f"   today    PRs {t['opened']:.0f}, reviewer {t['review_min'] / 60:.1f} h = "
          f"{t['review_min'] / 60 / FTE_H:.2f} engineer-weeks, model ${t['cost']:.0f}")
    w = week(r)
    print(f"   redesign PRs {w['prs']:.0f}, reviewer {w['reviewer_h']:.1f} h = {w['reviewer_h'] / FTE_H:.2f} "
          f"engineer-weeks, model ${w['model']:.0f}")
    print(f"   model $ = triage 200 x 0.05 + plan {r['triaged']:.0f} x 0.60 + loop {r['reproduced']:.0f} x 2.50 "
          f"+ review {r['opened']:.0f} x 0.40 = ${w['model']:.0f}")
    print(f"   sandbox {w['sandbox_h']:.1f} h + full CI {w['ci_h']:.1f} h a week; overnight slots needed "
          f"{w['slots']:.1f}")
    print("\n2. Scaling [D]")
    print(f"   {'x':>3} {'issues':>7} {'PRs':>6} {'kept':>6} {'reviewer h':>11} {'model $':>9} {'sandbox h':>10} "
          f"{'CI h':>7} {'slots':>6}")
    for x in (1, 3, 10):
        w = week(r, x)
        print(f"   {x:>3} {w['issues']:>7} {w['prs']:>6.0f} {w['kept']:>6.0f} {w['reviewer_h']:>11.1f} "
              f"{w['model']:>9.0f} {w['sandbox_h']:>10.1f} {w['ci_h']:>7.1f} {w['slots']:>6.1f}")
    print(f"   today's agent at 10x: reviewer {t['review_min'] * 10 / 60:.0f} h a week "
          f"= {t['review_min'] * 10 / 60 / FTE_H:.1f} engineer-weeks")
    print("\n3. Sensitivity: reviewer minutes per agent PR [D]")
    kept = r["merged"] - r["reverted"]
    for m in (10, 15, 25, 40):
        h = r["opened"] * m / 60
        print(f"   {m:>2} min per PR: reviewer {h:.1f} h a week, {r['opened'] * m / kept:.0f} min per kept change")
