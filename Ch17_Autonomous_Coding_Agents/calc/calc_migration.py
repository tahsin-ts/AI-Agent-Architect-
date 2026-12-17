# Scenario 04: worked numbers for the khttp v1 -> v2 campaign. [A] assumption, [D] derived.
SITES = 4180                                                     # call sites found by the index [A]
PATTERNS = {  # share of call sites by pattern, from a 30-repository sample fixed by hand [A]
    "literal timeout or none": (.52, "codemod"), "session rename only": (.15, "codemod"),
    "relies on default retries": (.04, "codemod"), "timeout from config or helper": (.13, "agent"),
    "wrapped in a local helper": (.08, "agent"), "custom Session subclass": (.05, "owner"),
    "retry policy worth changing": (.03, "owner")}
REVIEW_MIN = {"codemod": None, "agent": 2, "owner": 20}          # minutes per site [A]
HAND_MIN = 12                                                    # by hand, per site, everything [A]
REPOS, PR_REVIEW_MIN, AGENT_USD, BUILD_MIN = 300, 10, 0.35, 25    # [A]

lane = {}
for name, (share, l) in PATTERNS.items():
    lane[l] = lane.get(l, 0) + share
print("1. Who changes the call sites")
hours = 0
for l in ("codemod", "agent", "owner"):
    n = round(SITES * lane[l])
    if l == "codemod":
        h = REPOS * PR_REVIEW_MIN / 60
        how = f"codemod reviewed once, then {REPOS} PRs x {PR_REVIEW_MIN} min"
    else:
        h = n * REVIEW_MIN[l] / 60
        how = f"{n:,} sites x {REVIEW_MIN[l]} min"
    hours += h
    print(f"   {l:8} {lane[l]:>4.0%} = {n:>5,} sites   {how} = {h:.0f} h [D]")
print(f"   total about {hours:.0f} h of people's time, against {SITES:,} x {HAND_MIN} min = "
      f"{SITES * HAND_MIN / 60:.0f} h by hand [D]")
agent_sites = round(SITES * lane["agent"])
print("2. Cost and compute")
print(f"   agent model calls: {agent_sites} sites x ${AGENT_USD} = ${agent_sites * AGENT_USD:.0f} [D]")
print(f"   sandbox builds: {REPOS} repos x 2 builds x {BUILD_MIN} min = {REPOS * 2 * BUILD_MIN / 60:.0f} build hours [D]")
print("3. Waves")
waves = [("wave 0, platform team", 6, 1), ("wave 1, low risk", 30, 1), ("wave 2", 120, 2), ("wave 3, incl. payments", 144, 2)]
t = 0
for name, n, weeks in waves:
    t += weeks
    print(f"   {name:24} {n:>4} repos, {weeks} week(s), done by week {t}")
print(f"   all {sum(n for _, n, _ in waves)} repositories in {t} weeks, inside the 13-week quarter [D]")


def people_hours(sites, repos, codemod, owner=lane["owner"]):
    agent = 1 - codemod - owner
    return (repos * PR_REVIEW_MIN / 60 + sites * agent * REVIEW_MIN["agent"] / 60
            + sites * owner * REVIEW_MIN["owner"] / 60)


TEAMS, SLOTS = 60, 20            # owning teams and parallel sandbox builds at 1x [A]
print("4. Scaling: the same campaign at 3x and 10x the repositories [D]")
print(f"   {'x':>3} {'repos':>6} {'sites':>7} {'people h':>9} {'by hand h':>10} {'agent $':>8} "
      f"{'build h':>8} {'wall h':>7} {'owner h/team':>13}")
for x in (1, 3, 10):
    r, s = REPOS * x, SITES * x
    ph = people_hours(s, r, lane["codemod"])
    build = r * 2 * BUILD_MIN / 60
    print(f"   {x:>3} {r:>6,} {s:>7,} {ph:>9,.0f} {s * HAND_MIN / 60:>10,.0f} {s * lane['agent'] * AGENT_USD:>8,.0f} "
          f"{build:>8,.0f} {build / SLOTS:>7.1f} {s * lane['owner'] * REVIEW_MIN['owner'] / 60 / (TEAMS * x):>13.1f}")
print("5. Sensitivity: share of call sites the codemod covers (owner share fixed at 8%) [D]")
for cm in (.71, .60, .45, .30):
    ph = people_hours(SITES, REPOS, cm)
    print(f"   codemod {cm:.0%}, agent {1 - cm - lane['owner']:.0%}: people {ph:.0f} h, "
          f"agent $ {SITES * (1 - cm - lane['owner']) * AGENT_USD:.0f}")
