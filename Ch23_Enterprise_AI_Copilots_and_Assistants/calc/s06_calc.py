# Scenario 6 numbers: the company search and answer box nobody trusted.
# [A] assumed, [D] derived, [S] simulated replay, [M] measured in the story.

STAFF = 4_800
DAYS = 182                      # six months
QUERIES = 412_000               # [M]
DAILY_USERS = (2_900, 610)      # [M] first month, last month
ABANDON, REFORM = 0.58, 0.31    # [M] no click, rewrote the query
SUCCESS = 0.42                  # [M] clicked, stayed over 30 s, no rewrite

# 500 queries judged by staff from each department [M]
JUDGED = 500
TOP3_GOOD = 205
FAILS = [("best page was out of date or replaced", 110),
         ("an old copy ranked above the current page", 70),
         ("Ashgrove's own words or short forms not matched", 60),
         ("the source was never indexed (runbooks, HR)", 55)]
SUPERSEDED = 0.37               # [M] answers citing a replaced page

# the same 500 queries replayed after the fixes [S]
REPLAY_TOP3, REPLAY_SUPERSEDED, REPLAY_SUCCESS = 370, 0.06, 0.71

# permission sync [M]
ACL = {"nightly full sync": "up to 24 h", "the incident": "9 days"}
INCIDENT = {"file": "salary review sheet, shared with everyone by mistake",
            "fixed in source after": "2 hours", "still searchable for": "9 days",
            "people who saw it in an answer": 14}
SYNC_LOG = [  # night, job status, changes applied, changes in the source
    ("night 1", "success", 0, 131), ("night 2", "success", 0, 147),
    ("night 3", "success", 0, 122), ("night 4", "success", 0, 160),
    ("night 5", "success", 0, 98), ("night 6", "success", 0, 115),
    ("night 7", "success", 0, 171), ("night 8", "success", 0, 152),
    ("night 9", "success", 0, 144)]

FAILED_MIN = 6                  # [A] minutes lost to a failed search
RATE = 34                       # [A] GBP an hour
OPTIONS = [  # name, build weeks, licence and run GBP for 6 months, success
    ("A Retire; each tool's own search", 0, 0, 0.30),
    ("B Fix search: fresh, ranked, permissions", 8, 31_000, 0.66),
    ("C B + assistant for onboarding and runbooks", 14, 38_000, 0.71),
]
ENG_WEEK = 4_200                # [A] GBP per engineer-week
DOCS, CHANGES_DAY = 1_800_000, 9_500   # [A] documents, edits and shares a day


def lost_hours(success, queries=QUERIES):
    return queries * (1 - success) * FAILED_MIN / 60


if __name__ == "__main__":
    print("== Six months of logs")
    print(f"queries {QUERIES:,}; daily users {DAILY_USERS[0]:,} -> {DAILY_USERS[1]:,}")
    print(f"no click {ABANDON:.0%}; rewrote the query {REFORM:.0%}; "
          f"success {SUCCESS:.0%} [M]")
    print(f"hours lost to failed searches {lost_hours(SUCCESS):,.0f} "
          f"(GBP {lost_hours(SUCCESS) * RATE:,.0f}) [D]")
    print("\n== 500 judged queries")
    print(f"a good page in the top 3: {TOP3_GOOD} ({TOP3_GOOD / JUDGED:.0%})")
    for why, n in FAILS:
        print(f"  {why:<52}{n:>4}  {n / JUDGED:5.0%}")
    print(f"answers citing a page that has been replaced: {SUPERSEDED:.0%}")
    print("\n== Replay after the fixes [S]")
    print(f"good page in top 3 {TOP3_GOOD / JUDGED:.0%} -> {REPLAY_TOP3 / JUDGED:.0%}; "
          f"replaced pages cited {SUPERSEDED:.0%} -> {REPLAY_SUPERSEDED:.0%}; "
          f"success {SUCCESS:.0%} -> {REPLAY_SUCCESS:.0%}")
    print("\n== Permission sync log")
    for night, status, applied, src in SYNC_LOG:
        print(f"  {night:<8} status {status:<8} changes applied {applied:>3}  "
              f"changes in source {src:>4}")
    print(f"  missed changes {sum(s for *_, s in SYNC_LOG):,}; "
          f"the salary sheet was one of them")
    for k, v in INCIDENT.items():
        print(f"  {k}: {v}")
    print("\n== Options for the next six months")
    for name, wk, run, s in OPTIONS:
        build = wk * ENG_WEEK
        lost = lost_hours(s) * RATE
        print(f"{name:<46} build GBP {build:>6,}  run GBP {run:>6,}")
        print(f"   success {s:.0%}; time lost to failed searches GBP {lost:>9,.0f}; "
              f"total GBP {build + run + lost:>9,.0f}")
    print("\n== Scale")
    for x in (1, 3, 10):
        q_peak = QUERIES / DAYS * x * 0.15 / 3600
        print(f"{x}x: {DOCS * x:,} documents; {CHANGES_DAY * x:,} changes a day "
              f"({CHANGES_DAY * x / 86400:.2f}/s); queries at the peak hour "
              f"{q_peak * 3600:,.0f} ({q_peak:.2f}/s); late permission checks "
              f"{q_peak * 10:.1f}/s")
