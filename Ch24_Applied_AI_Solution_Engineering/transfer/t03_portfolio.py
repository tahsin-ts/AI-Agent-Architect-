"""Lab 03: a city council has six AI ideas and money for two."""
# name: value a year $, weeks, P(works), data ok?, harm if wrong,
#       person checks?, needs AI?   (all assumed [A])
IDEAS = [
    ("pothole photo triage", 210_000, 12, .85, True, 1, True, True),
    ("benefit fraud scoring", 400_000, 30, .60, True, 3, False, True),
    ("planning letter drafts", 160_000, 10, .80, True, 2, True, True),
    ("311 chatbot", 120_000, 16, .70, True, 3, False, True),
    ("bin route planner", 90_000, 6, .95, True, 1, True, False),
    ("tree risk from scans", 300_000, 26, .65, False, 2, True, True),
]
BUDGET_WEEKS = 26
COST_WEEK = 6_000                     # team cost per week [A]

def gates(i):
    name, v, wk, p, data, harm, person, ai = i
    if not ai:
        return "not AI: buy a solver"
    if not data:
        return "blocked: data not ready"
    if harm >= 3 and not person:
        return "blocked: harm 3, no person"
    return "pass"

def ev(i):
    name, v, wk, p, *_ = i
    return p * v - wk * COST_WEEK

rows = [(i, gates(i), ev(i)) for i in IDEAS]
for i, g, e in rows:
    print(f"{i[0]:24} EV {e:>9,.0f}  {g}")
ok = sorted((r for r in rows if r[1] == "pass"),
            key=lambda r: r[2] / r[0][2], reverse=True)
pick, weeks = [], 0
for i, g, e in ok:
    if weeks + i[2] <= BUDGET_WEEKS:
        pick.append(i[0]); weeks += i[2]
print("by value alone:", ", ".join(
    n for n, *_ in sorted(IDEAS, key=lambda x: -x[1])[:2]))
print(f"after gates: {', '.join(pick)} ({weeks} weeks)")
